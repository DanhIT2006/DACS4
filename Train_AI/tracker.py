"""Máy trạng thái: đếm thời gian vi phạm liên tục, quyết định cảnh báo và ghi sự kiện."""
from datetime import datetime, timezone

SOUND_IDS = {"distance": 1, "angle": 2, "both": 3}   # khớp 0001.mp3, 0002.mp3, 0003.mp3 trên thẻ nhớ


class ViolationTracker:
    def __init__(self, user_id, hold_sec=30, grace_sec=2, repeat_sec=60):
        self.user_id = user_id
        self.hold_sec = hold_sec
        self.grace_sec = grace_sec
        self.repeat_sec = repeat_sec
        self._reset()

    def _reset(self):
        self.start = None
        self.last_bad = None
        self.alerted_at = None
        self.seen = set()
        self.min_dist = None
        self.max_angle = None

    def elapsed(self, now):
        return 0.0 if self.start is None else now - self.start

    def _type(self):
        if "distance" in self.seen and "angle" in self.seen:
            return "both"
        return next(iter(self.seen)) if self.seen else "distance"

    def _finish(self):
        """Kết thúc đợt vi phạm; trả về sự kiện nếu đủ dài, ngược lại bỏ qua."""
        actions = []
        if self.start is not None:
            duration = self.last_bad - self.start
            if duration >= self.hold_sec:
                actions.append({
                    "type": "episode",
                    "payload": {
                        "userId": self.user_id,
                        "timestamp": datetime.fromtimestamp(self.start, tz=timezone.utc).isoformat(),
                        "distanceCm": None if self.min_dist is None else round(self.min_dist, 1),
                        "angleDeg": None if self.max_angle is None else round(self.max_angle, 1),
                        "violationType": self._type(),
                        "durationSec": int(round(duration)),
                        "alerted": True,
                    },
                })
        self._reset()
        return actions

    def update(self, now, dist_cm, angle_deg, dist_bad, angle_bad):
        """Gọi mỗi khung hình. Trả về danh sách hành động: 'alert' hoặc 'episode'."""
        actions = []
        if dist_bad or angle_bad:
            if self.start is None:
                self.start = now
            self.last_bad = now
            if dist_bad:
                self.seen.add("distance")
            if angle_bad:
                self.seen.add("angle")
            if dist_cm is not None:
                self.min_dist = dist_cm if self.min_dist is None else min(self.min_dist, dist_cm)
            if angle_deg is not None:
                self.max_angle = angle_deg if self.max_angle is None else max(self.max_angle, angle_deg)

            if now - self.start >= self.hold_sec and (
                    self.alerted_at is None or now - self.alerted_at >= self.repeat_sec):
                self.alerted_at = now
                vt = self._type()
                actions.append({"type": "alert", "violation": vt, "sound": SOUND_IDS[vt]})
        elif self.start is not None and now - self.last_bad >= self.grace_sec:
            actions.extend(self._finish())
        return actions

    def flush(self):
        """Gọi khi thoát chương trình để không mất đợt vi phạm đang diễn ra."""
        return self._finish()
