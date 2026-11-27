# Posture AI (Python + MediaPipe)

Đọc camera, tính góc tư thế, ghép với khoảng cách (giả lập hoặc ESP32), đếm 30s vi phạm,
cảnh báo và gửi sự kiện lên server Node.js.

## Cài đặt (Windows)

Cần Python 3.10 – 3.12 (nếu `pip install mediapipe` báo lỗi với Python mới hơn, cài Python 3.12).

```powershell
cd posture-ai
py -3.12 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python test_logic.py        # kiểm thử logic, không cần camera
```

## Chạy

Bật server Node.js trước (`npm run dev` trong posture-server), rồi:

```powershell
python main.py --hold 5     # demo nhanh: cảnh báo sau 5s thay vì 30s
python main.py              # chạy thật: 30s
python main.py --no-server  # chỉ in ra, không gửi server
```

Lần chạy đầu sẽ tự tải file model MediaPipe (vài MB) vào thư mục `models/`.

Phím tắt: `c` hiệu chuẩn · `r` xoá hiệu chuẩn · `n` giả lập ngồi gần · `f` giả lập ngồi xa · `q` thoát.

## Cách hoạt động

- **Góc (angle)**: lấy từ vai và tai. `--view front` (camera trước mặt) lấy giá trị lớn hơn giữa
  góc nghiêng cổ và độ nghiêng hai vai; `--view side` (camera bên hông) chỉ xét góc cổ so với phương thẳng đứng.
  Góc được tính so với tư thế chuẩn đã hiệu chuẩn.
- **Khoảng cách**: mặc định giả lập (phím n/f). Khi có ESP32: `--source serial --port COM3`.
- **Vi phạm** = khoảng cách < 40cm HOẶC góc > 15°, liên tục ≥ 30s (cho phép "đúng" tạm thời ≤ 2s).
  Còn sai thì nhắc lại mỗi 60s.
- **Ghi sự kiện**: khi đợt vi phạm kết thúc (và kéo dài ≥ 30s) mới gửi `POST /api/events`.
  Vi phạm ngắn hơn 30s (cúi nhặt đồ…) bị bỏ qua.
- **Âm thanh**: distance → `0001.mp3`, angle → `0002.mp3`, cả hai → `0003.mp3`.

## Giao thức Serial với ESP32 (để viết firmware sau)

- ESP32 → PC: `D:35.2\n` (cm), khoảng 10 lần/giây, baud 115200.
- PC → ESP32: `PLAY:1\n`, `PLAY:2\n`, `PLAY:3\n`.

## Chỉnh ngưỡng

Sửa trong `config.py`: `DIST_THRESHOLD_CM`, `ANGLE_THRESHOLD_DEG`, `HOLD_SECONDS`, `GRACE_SECONDS`...
