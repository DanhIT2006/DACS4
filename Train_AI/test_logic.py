"""Kiểm thử logic không cần camera/server:  python test_logic.py"""
from posture_math import Calibrator, compute_raw_angles, posture_angle
from tracker import ViolationTracker


def test_math():
    upright = {"l_sh": (300, 300), "r_sh": (200, 300), "ear": (250, 200)}
    neck, sh = compute_raw_angles(upright)
    assert abs(neck) < 0.01 and abs(sh) < 0.01, (neck, sh)

    lean = {"l_sh": (300, 300), "r_sh": (200, 300), "ear": (310, 200)}   # đầu lệch 60px, cao 100px
    neck, _ = compute_raw_angles(lean)
    assert 30 < abs(neck) < 32, neck

    tilt = {"l_sh": (300, 320), "r_sh": (200, 300), "ear": (250, 200)}
    _, sh = compute_raw_angles(tilt)
    assert 10 < abs(sh) < 12, sh

    raw = compute_raw_angles(lean)
    assert posture_angle(raw, (0, 0), "front") > 15
    assert posture_angle(raw, raw, "front") < 0.01          # có hiệu chuẩn -> lệch = 0
    print("OK  math")


def test_calibrator():
    c = Calibrator(duration=5, min_samples=10)
    c.start(0)
    status, base = None, None
    for i in range(60):
        status, base = c.update(i * 0.1, (5.0, -2.0))
        if status in ("done", "failed"):
            break
    assert status == "done" and base == (5.0, -2.0), (status, base)

    c.start(100)
    status, _ = c.update(106, None)                          # không thấy người
    assert status == "failed"
    print("OK  calibrator")


def run(tr, frames):
    """frames: danh sách (giây, dist_bad, angle_bad)."""
    out = []
    for t, d, a in frames:
        out += tr.update(float(t), 30.0 if d else 60.0, 20.0 if a else 5.0, d, a)
    return out


def test_tracker():
    # 1) Vi phạm 40s liên tục -> 1 cảnh báo tại 30s, 1 sự kiện khi kết thúc
    tr = ViolationTracker("u", 30, 2, 60)
    acts = run(tr, [(t, False, True) for t in range(0, 41)] + [(t, False, False) for t in range(41, 46)])
    alerts = [a for a in acts if a["type"] == "alert"]
    eps = [a for a in acts if a["type"] == "episode"]
    assert len(alerts) == 1 and alerts[0]["sound"] == 2, alerts
    assert len(eps) == 1 and eps[0]["payload"]["violationType"] == "angle"
    assert eps[0]["payload"]["durationSec"] == 40 and eps[0]["payload"]["alerted"] is True

    # 2) Vi phạm ngắn 10s (cúi nhặt đồ) -> không cảnh báo, không ghi
    tr = ViolationTracker("u", 30, 2, 60)
    acts = run(tr, [(t, True, False) for t in range(0, 11)] + [(t, False, False) for t in range(11, 20)])
    assert acts == [], acts

    # 3) Nhiễu 1s giữa chừng (< grace) -> vẫn tính là một đợt
    tr = ViolationTracker("u", 30, 2, 60)
    frames = [(t, True, False) for t in range(0, 20)] + [(20, False, False)] \
        + [(t, True, False) for t in range(21, 41)] + [(t, False, False) for t in range(41, 46)]
    acts = run(tr, frames)
    assert len([a for a in acts if a["type"] == "alert"]) == 1
    assert len([a for a in acts if a["type"] == "episode"]) == 1

    # 4) Cả hai loại -> 'both', âm thanh số 3
    tr = ViolationTracker("u", 30, 2, 60)
    frames = [(t, True, t >= 10) for t in range(0, 41)] + [(t, False, False) for t in range(41, 46)]
    acts = run(tr, frames)
    eps = [a for a in acts if a["type"] == "episode"]
    assert eps[0]["payload"]["violationType"] == "both"
    assert [a for a in acts if a["type"] == "alert"][0]["sound"] == 3

    # 5) Sai liên tục 100s -> nhắc lại: tại 30s và 90s
    tr = ViolationTracker("u", 30, 2, 60)
    acts = run(tr, [(t, True, False) for t in range(0, 101)])
    assert len([a for a in acts if a["type"] == "alert"]) == 2

    # 6) flush khi thoát giữa đợt vi phạm dài -> không mất sự kiện
    tr = ViolationTracker("u", 30, 2, 60)
    run(tr, [(t, True, False) for t in range(0, 50)])
    assert len(tr.flush()) == 1
    print("OK  tracker")


if __name__ == "__main__":
    test_math()
    test_calibrator()
    test_tracker()
    print("Tất cả kiểm thử đạt.")
