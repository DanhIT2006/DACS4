"""Trạm xử lý AI: camera -> MediaPipe -> góc tư thế + khoảng cách -> cảnh báo + gửi server.

Phím tắt:  c = hiệu chuẩn (ngồi đúng tư thế 5s)   r = xoá hiệu chuẩn
           n = giả lập ngồi gần   f = giả lập ngồi xa (chế độ mock)   q = thoát
"""
import argparse
import json
import os
import time
import urllib.request

import cv2
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

import config
from posture_math import Calibrator, compute_raw_angles, extract_points, posture_angle
from sender import EventSender
from sources import Alerter, MockDistance, SerialLink
from tracker import ViolationTracker

MODEL_DIR = "models"
MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
             "pose_landmarker_{v}/float16/1/pose_landmarker_{v}.task")


def parse_args():
    p = argparse.ArgumentParser(description="Trạm AI giám sát tư thế ngồi")
    p.add_argument("--hold", type=float, help="số giây vi phạm liên tục trước khi cảnh báo (mặc định 30)")
    p.add_argument("--source", choices=["mock", "serial"], help="nguồn khoảng cách")
    p.add_argument("--port", help="cổng Serial, ví dụ COM3")
    p.add_argument("--view", choices=["front", "side"], help="vị trí đặt camera")
    p.add_argument("--camera", type=int, help="chỉ số camera")
    p.add_argument("--no-server", action="store_true", help="không gửi lên server (chỉ in ra)")
    return p.parse_args()


def ensure_model(variant):
    os.makedirs(MODEL_DIR, exist_ok=True)
    path = os.path.join(MODEL_DIR, f"pose_landmarker_{variant}.task")
    if not os.path.exists(path):
        print(f"Đang tải model {variant} (lần đầu, vài MB)...")
        urllib.request.urlretrieve(MODEL_URL.format(v=variant), path)
    return path


def load_baseline():
    if os.path.exists(config.CALIBRATION_FILE):
        with open(config.CALIBRATION_FILE) as f:
            d = json.load(f)
        return (d["neck_deg"], d["shoulder_deg"])
    return None


def save_baseline(b):
    with open(config.CALIBRATION_FILE, "w") as f:
        json.dump({"neck_deg": b[0], "shoulder_deg": b[1]}, f)


def draw_hud(frame, lines, bad):
    color = (0, 0, 255) if bad else (0, 200, 0)
    y = 28
    for text in lines:
        cv2.putText(frame, text, (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.65, color, 2)
        y += 28


def main():
    args = parse_args()
    if args.hold is not None:
        config.HOLD_SECONDS = args.hold
    if args.source:
        config.DISTANCE_SOURCE = args.source
    if args.port:
        config.SERIAL_PORT = args.port
    if args.view:
        config.CAMERA_VIEW = args.view
    if args.camera is not None:
        config.CAMERA_INDEX = args.camera

    # --- MediaPipe (Tasks API) ---
    options = vision.PoseLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=ensure_model(config.MODEL_VARIANT)),
        running_mode=vision.RunningMode.VIDEO,
        num_poses=1,
    )
    landmarker = vision.PoseLandmarker.create_from_options(options)

    # --- Nguồn khoảng cách + cảnh báo + gửi server ---
    link = None
    mock = None
    if config.DISTANCE_SOURCE == "serial":
        link = SerialLink(config.SERIAL_PORT, config.SERIAL_BAUD)
        dist_source = link
    else:
        mock = MockDistance()
        dist_source = mock
    alerter = Alerter(link)
    sender = EventSender(config.SERVER_URL, enabled=not args.no_server)
    tracker = ViolationTracker(config.USER_ID, config.HOLD_SECONDS,
                               config.GRACE_SECONDS, config.REPEAT_ALERT_SECONDS)

    baseline = load_baseline()
    calibrator = Calibrator(config.CALIBRATION_SECONDS)

    def handle(actions):
        for a in actions:
            if a["type"] == "alert":
                alerter.alert(a["sound"], a["violation"])
            elif a["type"] == "episode":
                sender.send(a["payload"])

    cap = cv2.VideoCapture(config.CAMERA_INDEX)
    if not cap.isOpened():
        raise SystemExit("Không mở được camera. Thử --camera 1 hoặc đóng ứng dụng khác đang dùng camera.")

    t0 = time.monotonic()
    last_ts = -1
    print("Đang chạy. Nhấn 'c' để hiệu chuẩn, 'q' để thoát.")

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if config.MIRROR_VIEW:
                frame = cv2.flip(frame, 1)
            h, w = frame.shape[:2]
            now = time.time()

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            ts = int((time.monotonic() - t0) * 1000)
            ts = max(ts, last_ts + 1)       # timestamp phải tăng dần
            last_ts = ts
            result = landmarker.detect_for_video(
                mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), ts)

            raw = None
            angle = None
            if result.pose_landmarks:
                pts = extract_points(result.pose_landmarks[0], w, h, config.MIN_VISIBILITY)
                if pts:
                    raw = compute_raw_angles(pts)
                    angle = posture_angle(raw, baseline or (0.0, 0.0), config.CAMERA_VIEW)
                    # vẽ các điểm dùng để tính
                    for p in (pts["l_sh"], pts["r_sh"], pts["ear"]):
                        cv2.circle(frame, (int(p[0]), int(p[1])), 6, (255, 200, 0), -1)
                    mid = ((pts["l_sh"][0] + pts["r_sh"][0]) / 2, (pts["l_sh"][1] + pts["r_sh"][1]) / 2)
                    cv2.line(frame, (int(mid[0]), int(mid[1])),
                             (int(pts["ear"][0]), int(pts["ear"][1])), (255, 200, 0), 2)
                    cv2.line(frame, (int(pts["l_sh"][0]), int(pts["l_sh"][1])),
                             (int(pts["r_sh"][0]), int(pts["r_sh"][1])), (255, 200, 0), 2)

            # --- Hiệu chuẩn ---
            status, new_base = calibrator.update(now, raw)
            if status == "done":
                baseline = new_base
                save_baseline(baseline)
                print(f"Đã hiệu chuẩn: cổ {baseline[0]:.1f}°, vai {baseline[1]:.1f}°")
            elif status == "failed":
                print("Hiệu chuẩn thất bại: không thấy rõ người trong khung hình.")

            dist = dist_source.get()
            dist_bad = dist is not None and dist < config.DIST_THRESHOLD_CM
            angle_bad = angle is not None and angle > config.ANGLE_THRESHOLD_DEG

            if not calibrator.active:
                handle(tracker.update(now, dist, angle, dist_bad, angle_bad))

            # --- Hiển thị ---
            bad = dist_bad or angle_bad
            lines = [
                f"Distance: {'--' if dist is None else f'{dist:.0f} cm'}"
                f" (limit {config.DIST_THRESHOLD_CM})  {'BAD' if dist_bad else 'ok'}",
                f"Angle: {'no person' if angle is None else f'{angle:.1f} deg'}"
                f" (limit {config.ANGLE_THRESHOLD_DEG})  {'BAD' if angle_bad else 'ok'}",
                f"Bad posture: {tracker.elapsed(now):.0f}s / {config.HOLD_SECONDS:.0f}s",
                "Calibrated" if baseline else "Not calibrated (press c)",
            ]
            if calibrator.active:
                lines.append(f"CALIBRATING... sit straight {calibrator.progress(now) * 100:.0f}%")
            draw_hud(frame, lines, bad)
            cv2.imshow("Posture monitor", frame)

            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
            elif key == ord("c"):
                calibrator.start(now)
                print(f"Hiệu chuẩn {config.CALIBRATION_SECONDS}s: hãy ngồi thẳng, nhìn màn hình...")
            elif key == ord("r"):
                baseline = None
                if os.path.exists(config.CALIBRATION_FILE):
                    os.remove(config.CALIBRATION_FILE)
                print("Đã xoá hiệu chuẩn.")
            elif key == ord("n") and mock:
                mock.near()
            elif key == ord("f") and mock:
                mock.far()
    finally:
        handle(tracker.flush())
        sender.close()
        cap.release()
        cv2.destroyAllWindows()
        landmarker.close()
        if link:
            link.close()


if __name__ == "__main__":
    main()
