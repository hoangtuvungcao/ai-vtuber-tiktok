"""Server tĩnh + endpoint TTS cho dự án AI VTuber.

Chạy bằng python của venv dự án (đã cài gTTS):
    venv/bin/python serve.py [port=8077]

- Phục vụ toàn bộ thư mục dự án: /avatar/avatar.html, /models/Mimi.vrm,
  /bot-audio/*.mp3 ...
- GET /tts?text=...  -> tổng hợp giọng Google (nâng tông cho cute), có cache
  trong thư mục tts-cache/ để câu lặp lại phát ngay.
"""

import hashlib
import subprocess
import sys
import urllib.parse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "tts-cache"
CACHE.mkdir(exist_ok=True)
PITCH_UP = 1.10   # giọng C — anh chọn 26/11 (cao hơn một chút)
SPEED = 0.95      # tốc độ đi kèm giọng C

try:
    from gtts import gTTS
except ImportError:
    gTTS = None
    print("[serve] CẢNH BÁO: chưa cài gTTS — endpoint /tts sẽ không hoạt động.")


def synth(text: str) -> Path:
    key = hashlib.md5(text.encode("utf-8")).hexdigest()
    final = CACHE / f"{key}.mp3"
    if final.exists():
        return final
    raw = CACHE / f"{key}.raw.mp3"
    gTTS(text=text, lang="vi", slow=False).save(str(raw))
    try:
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(raw),
             "-af", f"asetrate=44100*{PITCH_UP},aresample=44100,atempo={SPEED / PITCH_UP:.3f}",
             str(final)],
            check=True, capture_output=True,
        )
        raw.unlink(missing_ok=True)
    except Exception:
        raw.rename(final)
    return final


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/tts":
            if gTTS is None:
                self.send_error(503, "gTTS chua duoc cai")
                return
            text = urllib.parse.parse_qs(parsed.query).get("text", [""])[0].strip()
            if not text:
                self.send_error(400, "thieu tham so text")
                return
            try:
                f = synth(text[:300])
            except Exception as e:
                self.send_error(502, f"TTS loi: {e}")
                return
            data = f.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "audio/mpeg")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        super().do_GET()

    def log_message(self, fmt, *args):
        pass  # yên lặng


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8077
    print(f"[serve] http://127.0.0.1:{port}/avatar/avatar.html")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
