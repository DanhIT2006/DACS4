# Posture Server

Server Node.js (Express + MongoDB + Socket.io) cho đồ án AIoT giám sát tư thế ngồi.

## Chạy lần đầu

```bash
npm install
cp .env.example .env     # Windows: copy .env.example .env
npm run seed             # sinh dữ liệu giả (user: danh01)
npm run dev              # chạy server tại http://localhost:3000
```

## API

| Method | Đường dẫn | Mô tả |
|---|---|---|
| GET | `/api/health` | Kiểm tra server + DB |
| POST | `/api/events` | Python gửi sự kiện vi phạm |
| GET | `/api/history?userId=danh01&page=1&limit=20` | Lịch sử (mới nhất trước) |
| GET | `/api/stats?userId=danh01&range=day\|week\|month` | Thống kê cho biểu đồ |

Socket.io: server phát sự kiện `posture:event` mỗi khi có `POST /api/events`.

### Ví dụ body POST /api/events

```json
{
  "userId": "danh01",
  "distanceCm": 35.2,
  "angleDeg": 18.4,
  "violationType": "both",
  "durationSec": 32,
  "alerted": true
}
```
`violationType`: `distance` | `angle` | `both`. `timestamp` (ISO 8601) không bắt buộc, mặc định là giờ hiện tại.

## Kết nối từ thiết bị khác

- Điện thoại thật và PC chung WiFi: dùng `http://<IP-LAN-của-PC>:3000` (xem IP bằng `ipconfig` / `ifconfig`).
- Android Emulator: dùng `http://10.0.2.2:3000`.
- Windows: nếu điện thoại không vào được, cho phép Node.js qua Firewall hoặc mở cổng 3000.
