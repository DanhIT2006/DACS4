"""Tính toán góc tư thế từ landmark. Chỉ dùng thư viện chuẩn để dễ kiểm thử."""
import math
from statistics import median

LEFT_EAR, RIGHT_EAR = 7, 8
LEFT_SHOULDER, RIGHT_SHOULDER = 11, 12


def wrap_line(angle):
    """Đưa góc của một đường thẳng về khoảng [-90, 90)."""
    return (angle + 90.0) % 180.0 - 90.0


def _vis(lm):
    v = getattr(lm, "visibility", None)
    return 1.0 if v is None else v


def extract_points(landmarks, width, height, min_visibility=0.5):
    """Lấy toạ độ pixel của vai trái/phải và tai (trung bình các tai nhìn thấy).
    Trả về None nếu không đủ độ tin cậy."""
    if (_vis(landmarks[LEFT_SHOULDER]) < min_visibility
            or _vis(landmarks[RIGHT_SHOULDER]) < min_visibility):
        return None

    def pt(i):
        return (landmarks[i].x * width, landmarks[i].y * height)

    ears = [pt(i) for i in (LEFT_EAR, RIGHT_EAR) if _vis(landmarks[i]) >= min_visibility]
    if not ears:
        return None
    ear = (sum(p[0] for p in ears) / len(ears), sum(p[1] for p in ears) / len(ears))
    return {"l_sh": pt(LEFT_SHOULDER), "r_sh": pt(RIGHT_SHOULDER), "ear": ear}


def compute_raw_angles(points):
    """Trả về (neck_deg, shoulder_deg), có dấu, chưa trừ tư thế chuẩn.
    - neck_deg: góc của đoạn vai -> tai so với phương thẳng đứng (0 = thẳng).
    - shoulder_deg: góc nghiêng của đường nối hai vai so với phương ngang (0 = ngang)."""
    l_sh, r_sh, ear = points["l_sh"], points["r_sh"], points["ear"]
    mid_sh = ((l_sh[0] + r_sh[0]) / 2.0, (l_sh[1] + r_sh[1]) / 2.0)
    dx = ear[0] - mid_sh[0]
    dy = ear[1] - mid_sh[1]          # trục y của ảnh hướng xuống
    neck = math.degrees(math.atan2(dx, -dy))
    shoulder = wrap_line(math.degrees(math.atan2(l_sh[1] - r_sh[1], l_sh[0] - r_sh[0])))
    return neck, shoulder


def posture_angle(raw, baseline=(0.0, 0.0), view="front"):
    """Độ lệch (>= 0) so với tư thế chuẩn.
    view='side'  : chỉ xét góc cổ.
    view='front' : lấy giá trị lớn hơn giữa góc cổ (nghiêng đầu) và độ nghiêng vai."""
    neck_dev = abs(raw[0] - baseline[0])
    if view == "side":
        return neck_dev
    shoulder_dev = abs(wrap_line(raw[1] - baseline[1]))
    return max(neck_dev, shoulder_dev)


class Calibrator:
    """Thu thập mẫu trong N giây khi người dùng ngồi đúng tư thế, lấy trung vị làm chuẩn."""

    def __init__(self, duration=5.0, min_samples=10):
        self.duration = duration
        self.min_samples = min_samples
        self.active = False
        self.t0 = 0.0
        self.samples = []

    def start(self, now):
        self.active = True
        self.t0 = now
        self.samples = []

    def progress(self, now):
        if not self.active:
            return 0.0
        return min((now - self.t0) / self.duration, 1.0)

    def update(self, now, raw):
        """Trả về (status, baseline): status là 'idle' | 'running' | 'done' | 'failed'."""
        if not self.active:
            return "idle", None
        if raw is not None:
            self.samples.append(raw)
        if now - self.t0 < self.duration:
            return "running", None
        self.active = False
        if len(self.samples) < self.min_samples:
            return "failed", None
        neck = median(s[0] for s in self.samples)
        shoulder = median(s[1] for s in self.samples)
        return "done", (neck, shoulder)
