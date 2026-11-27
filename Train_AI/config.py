
# Server Node.js
SERVER_URL = "http://localhost:3000/api/events"
USER_ID = "danh01"

# Camera
CAMERA_INDEX = 0
MIRROR_VIEW = True          # lật ngang hình cho giống soi gương
CAMERA_VIEW = "front"       # "front": camera đặt trước mặt | "side": camera đặt bên hông
MODEL_VARIANT = "lite"      # "lite" (nhanh) | "full" (chính xác hơn)
MIN_VISIBILITY = 0.5        # độ tin cậy tối thiểu của điểm landmark

# Ngưỡng "ngồi sai tư thế" (theo đề cương)
DIST_THRESHOLD_CM = 40      # khoảng cách < 40cm là vi phạm
ANGLE_THRESHOLD_DEG = 15    # góc lệch > 15 độ là vi phạm
HOLD_SECONDS = 30           # vi phạm liên tục quá 30s mới cảnh báo
GRACE_SECONDS = 2           # cho phép "đúng" tạm thời tối đa 2s mà không reset bộ đếm (chống nhiễu)
REPEAT_ALERT_SECONDS = 60   # nếu vẫn sai, nhắc lại sau mỗi 60s

# Hiệu chuẩn tư thế chuẩn
CALIBRATION_SECONDS = 5
CALIBRATION_FILE = "calibration.json"

# Nguồn khoảng cách
DISTANCE_SOURCE = "mock"    # "mock": giả lập bằng phím n/f | "serial": đọc từ ESP32
SERIAL_PORT = "COM3"        # xem trong Device Manager
SERIAL_BAUD = 115200
