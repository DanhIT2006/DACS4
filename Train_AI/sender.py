"""Gửi sự kiện lên server ở luồng nền để không làm đứng video."""
import queue
import threading
import time

import requests


class EventSender:
    def __init__(self, url, enabled=True, retries=3):
        self.url = url
        self.enabled = enabled
        self.retries = retries
        self.q = queue.Queue()
        self.thread = threading.Thread(target=self._worker, daemon=True)
        self.thread.start()

    def send(self, payload):
        if not self.enabled:
            print(f"[server tắt] {payload}")
            return
        self.q.put(payload)

    def _worker(self):
        while True:
            payload = self.q.get()
            if payload is None:
                return
            for attempt in range(1, self.retries + 1):
                try:
                    r = requests.post(self.url, json=payload, timeout=3)
                    if r.status_code == 201:
                        print(f"[server] đã lưu: {payload['violationType']} {payload['durationSec']}s")
                        break
                    print(f"[server] lỗi {r.status_code}: {r.text[:200]}")
                except requests.RequestException as e:
                    print(f"[server] lần {attempt} thất bại: {e}")
                time.sleep(2)

    def close(self, timeout=8):
        self.q.put(None)
        self.thread.join(timeout)
