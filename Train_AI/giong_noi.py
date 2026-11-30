import asyncio
import os
import edge_tts

VOICE = "vi-VN-HoaiMyNeural"

LINES = {
    "0001.mp3": "Bạn đang ngồi quá gần màn hình. Hãy ngồi lùi ra xa một chút.",
    "0002.mp3": "Bạn đang ngồi sai tư thế. Hãy ngồi thẳng lưng và đưa đầu về vị trí cân bằng.",
    "0003.mp3": "Bạn đang ngồi quá gần và sai tư thế. Hãy lùi ra xa và ngồi thẳng lưng.",
}

async def main():
    os.makedirs("mp3", exist_ok=True)
    for name, text in LINES.items():
        await edge_tts.Communicate(text, VOICE).save(os.path.join("mp3", name))
        print("Đã tạo", name)

asyncio.run(main())