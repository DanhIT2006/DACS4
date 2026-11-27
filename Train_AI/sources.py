"""Nguồn khoảng cách (giả lập hoặc ESP32 qua Serial) và bộ phát cảnh báo."""
import threading
import time


class MockDistance:
    """Giả lập cảm biến siêu âm: phím n = ngồi gần (30cm), f = ngồi xa (60cm)."""

    def __init__(self, default=60.0):
        self.value = default

    def near(self):
        self.value = 30.0

    def far(self):
        self.value = 60.0

    def get(self):
        return self.value


class SerialLink:
    """Kết nối ESP32. ESP32 gửi dòng 'D:35.2', PC gửi lệnh 'PLAY:1'."""

    def __init__(self, port, baud):
        import serial  # import muộn để chế độ mock không cần pyserial
        self.ser = serial.Serial(port, baud, timeout=0.2)
        time.sleep(2)  # ESP32 tự reset khi mở cổng Serial
        self._lock = threading.Lock()
        self._dist = None
        self._t = 0.0
        self._run = True
        threading.Thread(target=self._read_loop, daemon=True).start()

    def _read_loop(self):
        while self._run:
            try:
                line = self.ser.readline().decode(errors="ignore").strip()
            except Exception:
                time.sleep(0.2)
                continue
            if line.startswith("D:"):
                try:
                    v = float(line[2:])
                except ValueError:
                    continue
                with self._lock:
                    self._dist = v if 2 <= v <= 400 else None   # ngoài tầm đo của HC-SR04
                    self._t = time.time()

    def get(self):
        with self._lock:
            if time.time() - self._t > 1.5:   # mất tín hiệu
                return None
            return self._dist

    def send(self, text):
        self.ser.write((text + "\n").encode())

    def close(self):
        self._run = False
        try:
            self.ser.close()
        except Exception:
            pass


class Alerter:
    """Có ESP32: gửi lệnh PLAY:n để loa phát. Chưa có: in ra màn hình và kêu bíp (Windows)."""

    def __init__(self, link=None):
        self.link = link

    def alert(self, sound_id, violation):
        print(f"[ALERT] {violation} -> PLAY:{sound_id}")
        if self.link is not None:
            self.link.send(f"PLAY:{sound_id}")
        else:
            threading.Thread(target=self._beep, daemon=True).start()

    @staticmethod
    def _beep():
        try:
            import winsound
            winsound.Beep(1000, 400)
        except Exception:
            pass
