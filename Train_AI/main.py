import os
import time
import threading
import cv2
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

from posture_math import (
    NOSE,
    LEFT_EAR,
    RIGHT_EAR,
    LEFT_SHOULDER,
    RIGHT_SHOULDER,
    extract_features,
    load_calibration,
    save_calibration,
    classify_posture,
)
from tracker import PostureTracker
from sender import ServerClient

# ================= CẤU HÌNH =================
MODEL_PATH = os.path.join("models", "pose_landmarker_lite.task")
MP3_DIR = "mp3"
SERVER_URL = "http://127.0.0.1:3000"
CAMERA_INDEX = 0
PLAY_LOCAL_AUDIO = True

# Màu sắc HUD (BGR)
STATUS_COLORS = {
    "GOOD": (80, 200, 80),
    "TOO_CLOSE": (0, 0, 255),
    "FORWARD_HEAD": (0, 140, 255),
    "SLOUCHING": (0, 180, 255),
    "UNEVEN_SHOULDERS": (0, 220, 255),
    "SEDENTARY": (255, 100, 200),
}


def play_local_mp3(track_num):
    """Phát file mp3 cục bộ trên PC (chạy luồng riêng để không đứng hình webcam)."""
    if not PLAY_LOCAL_AUDIO or track_num <= 0:
        return
    filepath = os.path.join(MP3_DIR, f"{track_num:04d}.mp3")
    if not os.path.exists(filepath):
        return

    def _play():
        try:
            import pygame
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            if not pygame.mixer.music.get_busy():
                pygame.mixer.music.load(filepath)
                pygame.mixer.music.play()
        except Exception as e:
            print(f"[AUDIO] Không phát được loa PC ({e}). Bỏ qua.")

    threading.Thread(target=_play, daemon=True).start()


def draw_upper_body(frame, landmarks):
    """Vẽ các điểm mốc tai, vai, mũi và đường nối để kiểm tra góc trực quan."""
    h, w, _ = frame.shape
    key_ids = [NOSE, LEFT_EAR, RIGHT_EAR, LEFT_SHOULDER, RIGHT_SHOULDER]
    pts = {}

    for idx in key_ids:
        lm = landmarks[idx]
        x, y = int(lm.x * w), int(lm.y * h)
        pts[idx] = (x, y)
        cv2.circle(frame, (x, y), 6, (255, 220, 0), -1)

    # Đường nối 2 vai và nối tai - vai
    cv2.line(frame, pts[LEFT_SHOULDER], pts[RIGHT_SHOULDER], (0, 255, 0), 2)
    cv2.line(frame, pts[LEFT_EAR], pts[LEFT_SHOULDER], (255, 180, 0), 2)
    cv2.line(frame, pts[RIGHT_EAR], pts[RIGHT_SHOULDER], (255, 180, 0), 2)


def draw_hud(frame, posture, distance_cm, sitting_min, baseline, config, flash_msg=""):
    """Vẽ bảng thông số trạng thái trực tiếp lên cửa sổ webcam."""
    color = STATUS_COLORS.get(posture, (200, 200, 200))

    # Làm tối trực tiếp vùng khung góc trên trái
    sub = frame[10:175, 10:390]
    sub[:] = (sub * 0.35).astype(sub.dtype)

    dist_text = f"{distance_cm:.1f} cm" if distance_cm is not None else "N/A (No HC-SR04)"
    mute_text = "MUTED" if config.get("isMuted") else "ON"

    cv2.putText(frame, f"STATUS: {posture}", (22, 40),
                cv2.FONT_HERSHEY_SIMPLEX, 0.75, color, 2)
    cv2.putText(frame, f"HC-SR04: {dist_text} (Min: {config.get('minDistanceCm', 45)}cm)",
                (22, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (230, 230, 230), 1)
    cv2.putText(frame, f"SITTING: {sitting_min} / {config.get('sedentaryLimitMin', 45)} min | AUDIO: {mute_text}",
                (22, 98), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (230, 230, 230), 1)

    if baseline is None:
        cv2.putText(frame, "CHUA HIEU CHUAN! Bam [C] hoac App",
                    (22, 128), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 220, 255), 2)
    else:
        cv2.putText(frame, "CALIBRATED: OK | [C] Recalibrate | [Q] Quit",
                    (22, 128), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (160, 255, 160), 1)

    if flash_msg:
        cv2.putText(frame, flash_msg, (22, 160),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 2)


def main():
    if not os.path.exists(MODEL_PATH):
        raise FileNotFoundError(f"Không tìm thấy model MediaPipe tại: {MODEL_PATH}")

    # Khởi tạo MediaPipe PoseLandmarker (Tasks API)
    options = vision.PoseLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=MODEL_PATH),
        running_mode=vision.RunningMode.VIDEO,
        num_poses=1,
        min_pose_detection_confidence=0.5,
        min_pose_presence_confidence=0.5,
        min_tracking_confidence=0.5,
    )

    cap = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_DSHOW)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    if not cap.isOpened():
        raise RuntimeError("Không mở được webcam. Kiểm tra lại CAMERA_INDEX.")

    client = ServerClient(base_url=SERVER_URL)
    tracker = PostureTracker(alert_cooldown_sec=15)
    baseline = load_calibration()

    current_posture = "GOOD"
    current_sitting_min = 0
    last_timestamp_ms = 0
    flash_msg = ""
    flash_until = 0

    print("[START] Hệ thống AIoT giám sát tư thế đã khởi chạy. Bấm 'c' để hiệu chuẩn, 'q' để thoát.")

    with vision.PoseLandmarker.create_from_options(options) as landmarker:
        while True:
            ret, frame = cap.read()
            if not ret:
                time.sleep(0.05)
                continue

            frame = cv2.flip(frame, 1)
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)

            # Timestamp phải tăng nghiêm ngặt cho RunningMode.VIDEO
            now_ms = int(time.time() * 1000)
            if now_ms <= last_timestamp_ms:
                now_ms = last_timestamp_ms + 1
            last_timestamp_ms = now_ms

            detection = landmarker.detect_for_video(mp_image, now_ms)
            landmarks = detection.pose_landmarks[0] if detection.pose_landmarks else None
            features = extract_features(landmarks) if landmarks else None

            if landmarks:
                draw_upper_body(frame, landmarks)

            # 1. Đồng bộ 2 chiều với Server (nhận khoảng cách HC-SR04 + cấu hình + lệnh hiệu chuẩn)
            sync_data = client.sync_state(
                posture_type=current_posture,
                sitting_minutes=current_sitting_min,
            )
            config = sync_data.get("config", {})
            distance_cm = sync_data.get("distanceCm")
            is_present = (features is not None) or bool(sync_data.get("isPresent"))

            # 2. Xử lý hiệu chuẩn (từ App Android hoặc phím 'c')
            key = cv2.waitKey(1) & 0xFF
            if (sync_data.get("calibrateNow") or key == ord("c")) and features is not None:
                save_calibration(features)
                baseline = features
                flash_msg = "DA LUU TU THE CHUAN MOI!"
                flash_until = time.time() + 3.0
                print("[CALIBRATED] Tư thế chuẩn mới:", baseline)

            # 3. Phân loại tư thế (Sensor Fusion: HC-SR04 + MediaPipe)
            current_posture, source, severity = classify_posture(
                features=features,
                baseline=baseline,
                distance_cm=distance_cm,
                min_distance_cm=config.get("minDistanceCm", 45),
            )

            # 4. Lọc nhiễu Debounce & Đếm thời gian ngồi lâu
            track_res = tracker.update(current_posture, is_present, config)
            current_sitting_min = track_res["sitting_minutes"]

            if track_res["should_log"]:
                event_type = track_res["event_type"]
                track_num = track_res["trigger_track"]
                print(f"[ALERT] {event_type} | source={source} | dist={distance_cm}cm | track={track_num}")

                # Gửi lệnh phát loa cho ESP32 ngay lập tức
                client.sync_state(
                    posture_type=event_type,
                    sitting_minutes=current_sitting_min,
                    trigger_track=track_num,
                    force=True,
                )
                # Ghi log sự kiện vào MongoDB
                client.send_event(
                    posture_type=event_type,
                    source=source,
                    distance_cm=distance_cm,
                    duration_sec=track_res["duration_sec"],
                    severity=severity,
                )
                # Phát loa PC nếu đang bật chế độ test cục bộ và không bị Mute
                if not config.get("isMuted", False):
                    play_local_mp3(track_num)

            # 5. Vẽ giao diện HUD lên cửa sổ
            if time.time() > flash_until:
                flash_msg = ""
            draw_hud(frame, current_posture, distance_cm, current_sitting_min, baseline, config, flash_msg)

            cv2.imshow("AIoT Posture Monitor", frame)
            if key == ord("q"):
                break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()