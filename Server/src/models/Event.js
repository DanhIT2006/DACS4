const mongoose = require('mongoose');

const EventSchema = new mongoose.Schema({
  postureType: {
    type: String,
    enum: [
      'GOOD',
      'TOO_CLOSE',        // Từ cảm biến siêu âm HC-SR04
      'FORWARD_HEAD',     // Cúi cổ (MediaPipe)
      'SLOUCHING',        // Gù lưng (MediaPipe)
      'UNEVEN_SHOULDERS', // Lệch vai (MediaPipe)
      'SEDENTARY'         // Ngồi liên tục quá lâu
    ],
    required: true
  },
  source: {
    type: String,
    enum: ['CAMERA', 'ULTRASONIC', 'FUSION'],
    default: 'FUSION'
  },
  distanceCm: {
    type: Number,
    default: null // Lưu giá trị đo từ HC-SR04 (cm)
  },
  durationSec: {
    type: Number,
    default: 0 // Thời gian duy trì trạng thái (giây)
  },
  severity: {
    type: Number,
    min: 0,
    max: 3, // 0: Tốt, 1: Nhẹ, 2: Trung bình, 3: Nặng
    default: 1
  },
  timestamp: {
    type: Date,
    default: Date.now,
    index: true
  }
});

module.exports = mongoose.model('Event', EventSchema);