import time

TRACK_MAP = {
    "TOO_CLOSE": 1,
    "FORWARD_HEAD": 2,
    "SLOUCHING": 3,
    "UNEVEN_SHOULDERS": 3,
    "SEDENTARY": 4,
}


class PostureTracker:
    def __init__(self, alert_cooldown_sec=15):
        self.alert_cooldown_sec = alert_cooldown_sec

        # Trạng thái debounce cho lỗi tư thế
        self.current_bad_type = None
        self.bad_start_time = None
        self.last_alert_time = 0

        # Trạng thái đếm thời gian ngồi liên tục (Sedentary)
        self.sitting_start_time = None
        self.last_seen_time = None
        self.last_sedentary_alert = 0

    def update(self, posture_type, is_present, config):
        """
        Trả về dict kết quả để main.py quyết định có gửi Event/phát loa hay không:
        {
          "should_log": bool,
          "event_type": str | None,
          "duration_sec": int,
          "trigger_track": int,
          "sitting_minutes": int
        }
        """
        now = time.time()
        alert_delay = config.get("alertDelaySec", 5)
        sedentary_limit_min = config.get("sedentaryLimitMin", 45)

        result = {
            "should_log": False,
            "event_type": None,
            "duration_sec": 0,
            "trigger_track": 0,
            "sitting_minutes": 0,
        }

        # --- 1. Theo dõi hiện diện & thời gian ngồi liên tục ---
        if is_present:
            if self.sitting_start_time is None:
                self.sitting_start_time = now
            self.last_seen_time = now
            sitting_min = int((now - self.sitting_start_time) / 60)
            result["sitting_minutes"] = sitting_min

            # Nhắc đứng dậy nếu ngồi quá lâu (nhắc lại mỗi 10 phút nếu vẫn chưa đứng dậy)
            if sitting_min >= sedentary_limit_min and (now - self.last_sedentary_alert) >= 600:
                self.last_sedentary_alert = now
                result["should_log"] = True
                result["event_type"] = "SEDENTARY"
                result["duration_sec"] = sitting_min * 60
                result["trigger_track"] = TRACK_MAP["SEDENTARY"]
                return result
        else:
            # Rời khỏi bàn quá 120 giây -> reset đồng hồ ngồi liên tục
            if self.last_seen_time and (now - self.last_seen_time) > 120:
                self.sitting_start_time = None
            self.current_bad_type = None
            self.bad_start_time = None
            return result

        # --- 2. Debounce kiểm tra lỗi tư thế ---
        if posture_type == "GOOD":
            self.current_bad_type = None
            self.bad_start_time = None
            return result

        # Nếu đổi sang loại lỗi mới thì bắt đầu đếm lại từ đầu
        if posture_type != self.current_bad_type:
            self.current_bad_type = posture_type
            self.bad_start_time = now
            return result

        held_sec = now - self.bad_start_time
        if held_sec >= alert_delay and (now - self.last_alert_time) >= self.alert_cooldown_sec:
            self.last_alert_time = now
            result["should_log"] = True
            result["event_type"] = posture_type
            result["duration_sec"] = int(held_sec)
            result["trigger_track"] = TRACK_MAP.get(posture_type, 0)

        return result