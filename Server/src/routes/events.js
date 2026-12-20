const express = require('express');
const router = express.Router();
const Event = require('../models/Event');

// 1. Train_AI gửi sự kiện lỗi lên để lưu vào MongoDB
router.post('/events', async (req, res) => {
  try {
    const { postureType, source, distanceCm, durationSec, severity } = req.body;

    const event = await Event.create({
      postureType: postureType || 'GOOD',
      source: source || 'FUSION',
      distanceCm: typeof distanceCm === 'number' ? distanceCm : null,
      durationSec: durationSec || 0,
      severity: severity ?? 1,
    });

    // Bắn socket nếu sau này cần dùng realtime
    const io = req.app.get('io');
    if (io) io.emit('new_event', event);

    res.status(201).json(event);
  } catch (err) {
    console.error('[POST /api/events]', err.message);
    res.status(400).json({ error: err.message });
  }
});

// 2. App Android lấy danh sách lỗi (trả về mảng JSON đúng chuẩn List<PostureEvent>)
router.get('/events', async (req, res) => {
  try {
    const events = await Event.find()
      .sort({ timestamp: -1 })
      .limit(100);
    res.json(events);
  } catch (err) {
    console.error('[GET /api/events]', err.message);
    res.status(500).json({ error: err.message });
  }
});

module.exports = router;