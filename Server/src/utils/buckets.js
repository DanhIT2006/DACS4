
const OFFSET_MS = 7 * 3600 * 1000;
const TIMEZONE = 'Asia/Ho_Chi_Minh';

const RANGES = {
  day: { unit: 'hour', count: 24, format: '%Y-%m-%dT%H' },
  week: { unit: 'day', count: 7, format: '%Y-%m-%d' },
  month: { unit: 'day', count: 30, format: '%Y-%m-%d' },
};

function buildBuckets(range, now = Date.now()) {
  const cfg = RANGES[range];
  if (!cfg) return null;

  const step = cfg.unit === 'hour' ? 3600 * 1000 : 24 * 3600 * 1000;
  const keyLen = cfg.unit === 'hour' ? 13 : 10;

  // Cắt về đầu giờ/đầu ngày theo giờ địa phương
  const currentStart = Math.floor((now + OFFSET_MS) / step) * step;

  const keys = [];
  for (let i = cfg.count - 1; i >= 0; i--) {
    keys.push(new Date(currentStart - i * step).toISOString().slice(0, keyLen));
  }

  const since = new Date(currentStart - (cfg.count - 1) * step - OFFSET_MS);
  return { keys, since, format: cfg.format, timezone: TIMEZONE };
}

module.exports = { buildBuckets, OFFSET_MS, TIMEZONE };
