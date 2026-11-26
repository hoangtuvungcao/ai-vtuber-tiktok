"""Tổng hợp giọng nói tiếng Việt cho Miu/Mimi.

Engine chính: gTTS (giọng nữ Google, chạy ổn định trên PC của anh) rồi nâng
tông bằng ffmpeg để giọng ngọt và dễ thương hơn.

Ghi chú: edge-tts (giọng HoaiMy của Microsoft) đã thử nhiều lần trên cả PC
của anh và máy của Muse — dịch vụ của Microsoft liên tục trả lỗi
NoAudioReceived nên KHÔNG dùng làm engine chính. Nếu sau này dịch vụ đó
hoạt động lại, chỉ cần thay hàm _synth_raw() bên dưới.
"""

import subprocess
import tempfile
from pathlib import Path

from gtts import gTTS

LANG = "vi"
PITCH_UP = 1.10                # giọng C — anh chọn 26/11
SPEED = 0.95                   # tốc độ đi kèm giọng C


def _synth_raw(text: str, out: Path) -> None:
    gTTS(text=text, lang=LANG, slow=False).save(str(out))


def _pitch_up(src: Path, dst: Path) -> None:
    # asetrate đổi cao độ, atempo kéo tốc độ về gần như cũ
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(src),
            "-af", f"asetrate=44100*{PITCH_UP},aresample=44100,atempo={SPEED / PITCH_UP:.3f}",
            str(dst),
        ],
        check=True, capture_output=True,
    )


def synthesize(text: str) -> Path:
    """Trả về đường dẫn file .mp3 đã nâng tông, sẵn sàng để phát."""
    tmp = Path(tempfile.mkdtemp(prefix="miu_tts_"))
    raw, final = tmp / "raw.mp3", tmp / "cute.mp3"
    _synth_raw(text, raw)
    _pitch_up(raw, final)
    return final
