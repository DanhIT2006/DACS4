import asyncio
import os
import edge_tts

VOICE = "vi-VN-HoaiMyNeural"

ALERTS = {
    "0001.mp3": "Bạn đang ngồi quá gần màn hình, hãy lùi ra xa một chút nhé.",
    "0002.mp3": "Bạn đang cúi đầu hoặc rướn cổ về trước, hãy giữ thẳng cổ nhé.",
    "0003.mp3": "Vai của bạn đang bị lệch, hãy điều chỉnh lại tư thế cân bằng.",
    "0004.mp3": "Tư thế ngồi của bạn chưa đúng, hãy ngồi thẳng lưng lên nhé.",
}

async def main():
    os.makedirs("mp3", exist_ok=True)
    for name, text in ALERTS.items():
        path = os.path.join("mp3", name)
        for attempt in range(1, 4):
            try:
                await edge_tts.Communicate(text, VOICE).save(path)
                print(f"Đã tạo {name}")
                await asyncio.sleep(1.5)  # Nghỉ tránh bị server chặn
                break
            except Exception as e:
                print(f"Lỗi {name} (lần {attempt}): {e} -> thử lại...")
                await asyncio.sleep(2)

asyncio.run(main())