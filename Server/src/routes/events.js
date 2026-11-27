const express = require('express');
const Event = require('../models/Event');
const { buildBuckets } = require('../utils/buckets');

const router = express.Router();
const TYPES = ['distance', 'angle', 'both'];

function validateEvent(body) {
  const errors = [];
  const { userId, timestamp, distanceCm, angleDeg, violationType, durationSec } = body;

  if (typeof userId !== 'string' || !userId.trim()) errors.push('userId bắt buộc (chuỗi)');
  if (!TYPES.includes(violationType)) errors.push(`violationType phải là: ${TYPES.join(', ')}`);
  if (typeof durationSec !== 'number' || durationSec < 0) errors.push('durationSec bắt buộc (số >= 0)');
  if (distanceCm != null && typeof distanceCm !== 'number') errors.push('distanceCm phải là số');
  if (angleDeg != null && typeof angleDeg !== 'number') errors.push('angleDeg phải là số');
  if (timestamp != null && Number.isNaN(new Date(timestamp).getTime())) errors.push('timestamp không hợp lệ');

  return errors;
}

// Python gửi sự kiện vi phạm lên đây
router.post('/events', async (req, res, next) => {
  try {
    const errors = validateEvent(req.body || {});
    if (errors.length) return res.status(400).json({ errors });

    const { userId, timestamp, distanceCm, angleDeg, violationType, durationSec, alerted } = req.body;
    const event = await Event.create({
      userId: userId.trim(),
      timestamp: timestamp ? new Date(timestamp) : new Date(),
      distanceCm: distanceCm ?? null,
      angleDeg: angleDeg ?? null,
      violationType,
      durationSec,
      alerted: Boolean(alerted),
    });

    // Đẩy realtime cho app đang mở
    req.app.get('io').emit('posture:event', event);

    res.status(201).json(event);
  } catch (err) {
    next(err);
  }
});

// Lịch sử vi phạm (mới nhất trước), có phân trang
router.get('/history', async (req, res, next) => {
  try {
    const page = Math.max(parseInt(req.query.page) || 1, 1);
    const limit = Math.min(Math.max(parseInt(req.query.limit) || 20, 1), 200);

    const filter = {};
    if (req.query.userId) filter.userId = req.query.userId;
    if (req.query.from || req.query.to) {
      filter.timestamp = {};
      if (req.query.from) filter.timestamp.$gte = new Date(req.query.from);
      if (req.query.to) filter.timestamp.$lte = new Date(req.query.to);
    }

    const [items, total] = await Promise.all([
      Event.find(filter).sort({ timestamp: -1 }).skip((page - 1) * limit).limit(limit).lean(),
      Event.countDocuments(filter),
    ]);

    res.json({ page, limit, total, items });
  } catch (err) {
    next(err);
  }
});

// Thống kê cho biểu đồ: range = day | week | month
router.get('/stats', async (req, res, next) => {
  try {
    const { userId } = req.query;
    const range = req.query.range || 'week';
    if (!userId) return res.status(400).json({ error: 'Thiếu userId' });

    const b = buildBuckets(range);
    if (!b) return res.status(400).json({ error: 'range phải là day, week hoặc month' });

    const match = { userId, timestamp: { $gte: b.since } };

    const [bucketRows, typeRows] = await Promise.all([
      Event.aggregate([
        { $match: match },
        {
          $group: {
            _id: { $dateToString: { format: b.format, date: '$timestamp', timezone: b.timezone } },
            events: { $sum: 1 },
            durationSec: { $sum: '$durationSec' },
            alerts: { $sum: { $cond: ['$alerted', 1, 0] } },
          },
        },
      ]),
      Event.aggregate([
        { $match: match },
        { $group: { _id: '$violationType', events: { $sum: 1 }, durationSec: { $sum: '$durationSec' } } },
      ]),
    ]);

    // Điền 0 cho các mốc không có dữ liệu để biểu đồ liền mạch
    const map = new Map(bucketRows.map((r) => [r._id, r]));
    const series = b.keys.map((key) => {
      const r = map.get(key);
      return {
        bucket: key,
        events: r ? r.events : 0,
        durationSec: r ? r.durationSec : 0,
        alerts: r ? r.alerts : 0,
      };
    });

    const byType = { distance: 0, angle: 0, both: 0 };
    typeRows.forEach((r) => { byType[r._id] = r.events; });

    const totals = {
      events: series.reduce((s, x) => s + x.events, 0),
      durationSec: series.reduce((s, x) => s + x.durationSec, 0),
      alerts: series.reduce((s, x) => s + x.alerts, 0),
      byType,
    };

    res.json({ userId, range, since: b.since, totals, series });
  } catch (err) {
    next(err);
  }
});

module.exports = router;
