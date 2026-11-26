"""Vòng lặp chính của Miu — AI VTuber TikTok.

Luồng: TikTok LIVE events -> hàng đợi ưu tiên -> não AI -> TTS -> phát tiếng
+ gửi tín hiệu (nhép miệng/biểu cảm) tới trang nhân vật 3D qua WebSocket.

Ưu tiên xử lý (giữ chân người xem):
  quà tặng > follow > người mới vào > bình luận thường > câu lấp khoảng trống

Chạy:  python -m bot.main   (sau khi điền .env)
"""

import asyncio
import json
import os
import random
import subprocess
import time

import websockets
from dotenv import load_dotenv
from openai import AsyncOpenAI
from TikTokLive import TikTokLiveClient
from TikTokLive.events import (
    CommentEvent,
    ConnectEvent,
    FollowEvent,
    GiftEvent,
    JoinEvent,
)

from .persona import CANNED, CHARACTER_NAME, SYSTEM_PROMPT
from .tts import synthesize

load_dotenv()

USERNAME = os.environ["TIKTOK_USERNAME"]
WS_PORT = int(os.getenv("AVATAR_WS_PORT", "8765"))
HTTP_PORT = int(os.getenv("AVATAR_HTTP_PORT", "8077"))
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIO_DIR = os.path.join(PROJECT_ROOT, "bot-audio")
os.makedirs(AUDIO_DIR, exist_ok=True)
llm = AsyncOpenAI(
    api_key=os.environ["LLM_API_KEY"],
    base_url=os.getenv("LLM_BASE_URL", "https://api.openai.com/v1"),
)
MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")

# Hàng đợi: (độ ưu tiên, thời điểm, nội dung cần nói, biểu cảm)
speech_queue: asyncio.PriorityQueue = asyncio.PriorityQueue()
avatar_clients: set = set()
chat_history: list[dict] = []          # trí nhớ ngắn của buổi live
last_spoke_at = 0.0


def enqueue(priority: int, text: str, emotion: str = "happy") -> None:
    speech_queue.put_nowait((priority, time.time(), text, emotion))


async def broadcast_avatar(payload: dict) -> None:
    if avatar_clients:
        msg = json.dumps(payload)
        await asyncio.gather(
            *(ws.send(msg) for ws in avatar_clients), return_exceptions=True
        )


async def avatar_server(websocket) -> None:
    avatar_clients.add(websocket)
    try:
        await websocket.wait_closed()
    finally:
        avatar_clients.discard(websocket)


async def ask_brain(user_name: str, comment: str) -> str:
    """Gọi LLM với persona của Miu; câu trả lời ngắn để đọc thành tiếng."""
    chat_history.append({"role": "user", "content": f"{user_name}: {comment}"})
    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + chat_history[-12:]
    resp = await llm.chat.completions.create(
        model=MODEL, messages=messages, max_tokens=90, temperature=0.9,
    )
    reply = resp.choices[0].message.content.strip()
    chat_history.append({"role": "assistant", "content": reply})
    return reply


def _audio_duration(path: str) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", path],
        capture_output=True, text=True,
    )
    try:
        return float(out.stdout.strip())
    except ValueError:
        return 2.5


async def speaker_loop() -> None:
    """Lấy từng câu trong hàng đợi, tổng hợp giọng, để trang nhân vật phát
    tiếng + nhép miệng theo (trang nhân vật là nơi phát âm thanh duy nhất)."""
    global last_spoke_at
    counter = 0
    while True:
        _, _, text, emotion = await speech_queue.get()
        counter += 1
        src = await asyncio.to_thread(synthesize, text)
        name = f"line_{int(time.time())}_{counter}.mp3"
        dst = os.path.join(AUDIO_DIR, name)
        with open(src, "rb") as f_in, open(dst, "wb") as f_out:
            f_out.write(f_in.read())
        duration = await asyncio.to_thread(_audio_duration, dst)
        await broadcast_avatar({
            "type": "speak_start", "text": text, "emotion": emotion,
            "audio_url": f"http://127.0.0.1:{HTTP_PORT}/bot-audio/{name}",
        })
        await asyncio.sleep(duration + 0.2)
        last_spoke_at = time.time()
        await broadcast_avatar({"type": "speak_end"})


async def idle_loop() -> None:
    """Phòng im quá 12 giây thì Miu tự bắt chuyện để giữ người xem."""
    while True:
        await asyncio.sleep(4)
        if speech_queue.empty() and time.time() - last_spoke_at > 12:
            enqueue(9, random.choice(CANNED["idle"]), "smile")


client = TikTokLiveClient(unique_id=USERNAME)


@client.on(ConnectEvent)
async def on_connect(event: ConnectEvent) -> None:
    enqueue(0, f"Chào cả nhà! {CHARACTER_NAME} lên live rồi nè, vào chơi với Miu nha~", "happy")


@client.on(JoinEvent)
async def on_join(event: JoinEvent) -> None:
    enqueue(3, random.choice(CANNED["join"]).format(name=event.user.nickname), "smile")


@client.on(FollowEvent)
async def on_follow(event: FollowEvent) -> None:
    enqueue(2, random.choice(CANNED["follow"]).format(name=event.user.nickname), "happy")


@client.on(GiftEvent)
async def on_gift(event: GiftEvent) -> None:
    if event.gift.streakable and not event.streaking:
        return  # chờ chuỗi quà kết thúc mới cảm ơn một lần
    text = random.choice(CANNED["gift"]).format(
        name=event.user.nickname, gift=event.gift.name)
    enqueue(1, text, "excited")


@client.on(CommentEvent)
async def on_comment(event: CommentEvent) -> None:
    reply = await ask_brain(event.user.nickname, event.comment)
    enqueue(5, reply, "smile")


async def main() -> None:
    async with websockets.serve(avatar_server, "127.0.0.1", WS_PORT):
        await asyncio.gather(speaker_loop(), idle_loop(), client.start())


if __name__ == "__main__":
    asyncio.run(main())
