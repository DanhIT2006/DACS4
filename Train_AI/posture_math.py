import json
import math
import os

CALIB_FILE = "calibration.json"

NOSE = 0
LEFT_EAR = 7
RIGHT_EAR = 8
LEFT_SHOULDER = 11
RIGHT_SHOULDER = 12


def extract_features(landmarks):
    """
    Trích xuất 3 đặc trưng tư thế từ 33 điểm MediaPipe Pose:
    - shoulder_tilt_deg: Độ nghiêng vai (độ) -> phát hiện Lệch vai
    - neck_ratio: Tỷ lệ khoảng cách dọc từ tai tới vai / độ rộng vai -> phát hiện Cúi cổ
    - shoulder_y: Cao độ trung bình của vai (0..1, càng lớn càng thấp) -> phát hiện Gù lưng
    """
    l_sh = landmarks[LEFT_SHOULDER]
    r_sh = landmarks[RIGHT_SHOULDER]
    l_ear = landmarks[LEFT_EAR]
    r_ear = landmarks[RIGHT_EAR]

    # Độ rộng vai 
    sh_width = math.hypot(l_sh.x - r_sh.x, l_sh.y - r_sh.y)
    if sh_width < 1e-4:
        return None

    # 1. Góc nghiêng vai (độ)
    dx = abs(l_sh.x - r_sh.x)
    dy = l_sh.y - r_sh.y
    shoulder_tilt_deg = math.degrees(math.atan2(dy, dx))

    # 2. Tỷ lệ chiều cao cổ (trung điểm vai - trung điểm tai) / độ rộng vai
    mid_sh_y = (l_sh.y + r_sh.y) / 2.0
    mid_ear_y = (l_ear.y + r_ear.y) / 2.0
    neck_ratio = (mid_sh_y - mid_ear_y) / sh_width

    return {
        "shoulder_tilt_deg": round(shoulder_tilt_deg, 2),
        "neck_ratio": round(neck_ratio, 3),
        "shoulder_y": round(mid_sh_y, 3),
    }


def save_calibration(features, path=CALIB_FILE):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(features, f, indent=2)


REQUIRED_KEYS = {"shoulder_tilt_deg", "neck_ratio", "shoulder_y"}

def load_calibration(path=CALIB_FILE):
    if not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not REQUIRED_KEYS.issubset(data.keys()):
            print("[WARN] calibration.json sai định dạng cũ, cần hiệu chuẩn lại.")
            return None
        return data
    except Exception:
        return None


def classify_posture(features, baseline, distance_cm=None, min_distance_cm=45):
    """
    Sensor Fusion: Kết hợp HC-SR04 (khoảng cách) + MediaPipe (góc tư thế).
    Trả về tuple: (posture_type, source, severity)
    """
    # Ưu tiên 1: Cảm biến siêu âm phát hiện ngồi quá gần màn hình
    if distance_cm is not None and distance_cm < min_distance_cm:
        severity = 3 if distance_cm < (min_distance_cm - 10) else 2
        return "TOO_CLOSE", "ULTRASONIC", severity

    if features is None or baseline is None:
        return "GOOD", "CAMERA", 0

    # Ngưỡng lệch so với tư thế chuẩn đã hiệu chuẩn
    neck_drop = baseline["neck_ratio"] - features["neck_ratio"]
    sh_drop = features["shoulder_y"] - baseline["shoulder_y"]
    tilt_diff = abs(features["shoulder_tilt_deg"] - baseline["shoulder_tilt_deg"])

    # Ưu tiên 2: Cúi cổ / đưa mặt về trước (khoảng cách tai-vai bị rút ngắn)
    if neck_drop > 0.12:
        severity = 3 if neck_drop > 0.22 else 2
        return "FORWARD_HEAD", "FUSION", severity

    # Ưu tiên 3: Gù lưng / sụp vai xuống thấp hơn mốc chuẩn
    if sh_drop > 0.06:
        severity = 2 if sh_drop > 0.10 else 1
        return "SLOUCHING", "CAMERA", severity

    # Ưu tiên 4: Nghiêng người / lệch vai trái-phải quá 8 độ
    if tilt_diff > 8.0:
        severity = 2 if tilt_diff > 14.0 else 1
        return "UNEVEN_SHOULDERS", "CAMERA", severity

    return "GOOD", "FUSION", 0