# Mimi — AI VTuber livestream TikTok

Nhân vật anime 3D chạy bằng AI: tự đọc bình luận, cảm ơn quà tặng, chào người mới vào phòng và trò chuyện giữ chân người xem trên TikTok LIVE — nói tiếng Việt bằng giọng nữ, nhép miệng theo tiếng thật, có biểu cảm và vẫy tay chào.

![Mimi vẫy tay chào khán giả](docs/images/mimi-vay-tay.png)

## Tính năng

- **Nhân vật 3D thời gian thực** (định dạng VRM, dựng bằng three.js + three-vrm): chớp mắt, thở, lắc đầu tự nhiên, đung đưa tay, **vẫy tay chào** khi vui hoặc có người tặng quà.
- **Nhép miệng theo âm lượng giọng nói thật** (WebAudio analyser), không nhép mò.
- **Giọng nữ tiếng Việt**: gTTS + nâng tông bằng ffmpeg (đã tinh chỉnh: pitch 1.10, tốc độ 0.95 — nghe ngọt, không bị "bóp").
- **Bot tương tác TikTok LIVE** qua TikTokLive: chào người vào phòng, cảm ơn follow, cảm ơn quà theo tên món quà, trả lời bình luận bằng LLM (API tương thích OpenAI).
- **Hàng đợi phát biểu theo độ ưu tiên**: quà tặng → follow → người mới vào → bình luận → câu lấp khoảng trống khi phòng im lặng quá 12 giây.
- **Đổi trang phục ngay trên trang nhân vật**: váy hồng / váy tím / váy xanh.
- **Chế độ xem thử (demo)**: chưa cần chạy bot, mở trang là Mimi tự nói luân phiên 14 câu mẫu, không lặp nhàm chán.
- **Phụ đề trực tiếp** hiển thị câu đang nói.

| Váy hồng (mặc định) | Váy tím |
|---|---|
| ![Mimi váy hồng](docs/images/mimi-vay-hong.png) | ![Mimi váy tím](docs/images/mimi-vay-tim.png) |

## Kiến trúc

```text
TikTok LIVE (comment / quà / follow / join)
        │  TikTokLive
        ▼
   bot/main.py ── hàng đợi ưu tiên ──► não LLM (persona trong bot/persona.py)
        │                                    │
        │              bot/tts.py (gTTS + ffmpeg nâng tông)
        │                                    ▼
        │                            file .mp3 trong bot-audio/
        ├── WebSocket :8765 ──► lệnh nói + đường dẫn audio
        ▼                                    │
   serve.py :8077 ── phục vụ trang + endpoint /tts (có cache)
        │
        ▼
   avatar/avatar.html ── nhân vật 3D phát tiếng, nhép miệng, biểu cảm
        │
        ▼
   OBS (Browser Source) ──► TikTok (qua stream key / LIVE Studio)
```

## Yêu cầu

- Python 3.11+
- `ffmpeg` (nâng tông giọng + đọc thời lượng audio)
- Trình duyệt hiện đại có WebGL2 (Chrome/Edge/Firefox)
- Khi live thật: OBS Studio và quyền phát LIVE trên TikTok (stream key hoặc LIVE Studio)

## Cài đặt

```bash
git clone https://github.com/hoangtuvungcao/ai-vtuber-tiktok.git
cd ai-vtuber-tiktok
python3 -m venv venv
venv/bin/pip install -r requirements.txt
cp .env.example .env   # điền TIKTOK_USERNAME và LLM_API_KEY
```

## Chạy

**1. Server trang nhân vật + giọng nói** (bắt buộc):

```bash
venv/bin/python serve.py 8077
```

Mở trình duyệt tại **http://localhost:8077/avatar/avatar.html** — Mimi xuất hiện và tự nói ở chế độ xem thử. Bấm vào trang một lần để trình duyệt cho phép phát tiếng, rồi dùng các nút bên dưới (Nói thử / Vẫy tay / Cười / Ngạc nhiên / đổi váy).

**2. Bot TikTok** (khi muốn nối vào phòng live thật):

```bash
venv/bin/python -m bot.main
```

**3. Phát lên TikTok**: thêm trang nhân vật vào OBS bằng *Browser Source* (URL như trên, kích thước 1280×720), rồi phát bằng stream key của buổi live.

## Cấu hình giọng

Trong `serve.py` và `bot/tts.py`:

- `PITCH_UP = 1.10` — hệ số nâng tông (1.0 = giọng gốc; quá 1.14 nghe bị "bóp").
- `SPEED = 0.95` — tốc độ nói (nhỏ hơn 1 = chậm lại).

> Ghi chú: edge-tts (giọng HoaiMy của Microsoft) từng được thử nghiệm nhưng dịch vụ liên tục trả lỗi `NoAudioReceived` nên dự án dùng gTTS làm engine chính.

## Model 3D & giấy phép

- **Mimi** được tuỳ biến từ **Bibi** — model mẫu VRoid của pixiv, giấy phép **CC0** (dùng thương mại, chỉnh sửa tự do, không cần ghi công). Các thay đổi: tóc nâu → hồng, mắt xanh ngọc → tím, váy xanh → thêm bản hồng và tím, đổi tên nhân vật. Chi tiết các model đã khảo sát nằm ở [models/MODELS.md](models/MODELS.md).
- Thư viện `three.js` và `@pixiv/three-vrm` (đóng gói sẵn trong `avatar/lib/`) — giấy phép MIT.
- Mã nguồn của dự án — giấy phép MIT, xem [LICENSE](LICENSE).

## Cấu trúc thư mục

```text
├── avatar/
│   ├── avatar.html        # trang nhân vật 3D (toàn bộ logic hiển thị)
│   └── lib/               # three.js + three-vrm đóng gói sẵn (không cần CDN)
├── bot/
│   ├── main.py            # vòng lặp chính: sự kiện TikTok → hàng đợi → phát biểu
│   ├── persona.py         # tính cách nhân vật + câu thoại mẫu
│   └── tts.py             # tổng hợp giọng (gTTS + nâng tông)
├── models/                # Mimi.vrm + 2 biến thể váy (+ MODELS.md)
├── serve.py               # server tĩnh + endpoint /tts có cache
├── requirements.txt
└── .env.example
```

## Trạng thái & lộ trình

Đã xong: nhân vật 3D hoàn chỉnh (cử động, biểu cảm, vẫy tay, đổi váy), giọng nói tiếng Việt, trang xem thử tự nói, bot đọc sự kiện TikTok + trả lời bằng LLM.

Đang làm tiếp:

- [ ] Nối bot vào buổi LIVE thật và cấu hình OBS + stream key.
- [ ] Diễn hoạt toàn thân (đi lại, nhảy) bằng file .vrma.
- [ ] Chế độ hát (giọng hát riêng thay cho giọng nói).
- [ ] Bảng xếp hạng fan + mini-game trong live (đoán số, đố vui).

## Lưu ý

- Khi phát sóng, hãy gắn nhãn nội dung do AI tạo theo chính sách của TikTok và luôn có người giám sát buổi live.
- Dự án không tự động đăng nhập tài khoản TikTok của bất kỳ ai; chủ kênh tự đăng nhập và bấm phát.
