import time
import threading
import requests


class ServerClient:
    def __init__(self, base_url="http://127.0.0.1:3000"):
        self.base_url = base_url.rstrip("/")
        self.last_sync_time = 0
        self._lock = threading.Lock()
        self._syncing = False
        self._pending_calibrate = False

        self.cached_state = {
            "config": {
                "minDistanceCm": 45,
                "alertDelaySec": 5,
                "sedentaryLimitMin": 45,
                "isMuted": False,
            },
            "calibrateNow": False,
            "distanceCm": None,
            "isPresent": False,
        }

    def _do_sync(self, posture_type, sitting_minutes, trigger_track):
        try:
            res = requests.post(
                f"{self.base_url}/api/control/ai-sync",
                json={
                    "postureType": posture_type,
                    "sittingMinutes": sitting_minutes,
                    "triggerTrack": trigger_track,
                },
                timeout=1.0,
            )
            if res.status_code == 200:
                data = res.json()
                with self._lock:
                    self.cached_state = data
                    if data.get("calibrateNow"):
                        self._pending_calibrate = True
        except requests.RequestException:
            pass
        finally:
            self._syncing = False

    def sync_state(self, posture_type, sitting_minutes, trigger_track=0, force=False):
        """Trả về dữ liệu cache ngay lập tức (0ms delay), đẩy HTTP xuống luồng ngầm."""
        now = time.time()
        should_call = force or trigger_track > 0 or (now - self.last_sync_time) >= 1.0

        if should_call and not self._syncing:
            self.last_sync_time = now
            self._syncing = True
            threading.Thread(
                target=self._do_sync,
                args=(posture_type, sitting_minutes, trigger_track),
                daemon=True,
            ).start()

        with self._lock:
            state_copy = dict(self.cached_state)
            state_copy["calibrateNow"] = self._pending_calibrate
            self._pending_calibrate = False  # Chỉ kích hoạt 1 lần
            return state_copy

    def send_event(self, posture_type, source, distance_cm, duration_sec, severity):
        """Gửi log bất đồng bộ để không khựng hình khi báo lỗi."""
        def _send():
            try:
                requests.post(
                    f"{self.base_url}/api/events",
                    json={
                        "postureType": posture_type,
                        "source": source,
                        "distanceCm": distance_cm,
                        "durationSec": duration_sec,
                        "severity": severity,
                    },
                    timeout=1.0,
                )
            except requests.RequestException:
                pass

        threading.Thread(target=_send, daemon=True).start()