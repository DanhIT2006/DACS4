// Sinh dữ liệu giả 14 ngày để làm app khi chưa có phần cứng.
// Chạy:  npm run seed             (thêm vào)
//        npm run seed -- --reset  (xoá dữ liệu cũ của user rồi sinh lại)
require('dotenv').config();
const mongoose = require('mongoose');
const Event = require('../src/models/Event');

const MONGO_URI = process.env.MONGO_URI || 'mongodb://127.0.0.1:27017/posture_db';
const args = process.argv.slice(2);
const reset = args.includes('--reset');
const userId = args.find((a) => !a.startsWith('--')) || 'danh01';

const DAYS = 14;
const HOURS = [8, 9, 10, 11, 13, 14, 15, 16, 17, 20, 21, 22]; // giờ làm việc/học (giờ VN)
const rand = (min, max) => Math.random() * (max - min) + min;
const randInt = (min, max) => Math.floor(rand(min, max + 1));
const round1 = (x) => Math.round(x * 10) / 10;

function makeEvent(ts) {
  const r = Math.random();
  const violationType = r < 0.4 ? 'distance' : r < 0.8 ? 'angle' : 'both';
  const hasDist = violationType !== 'angle';
  const hasAngle = violationType !== 'distance';
  return {
    userId,
    timestamp: ts,
    distanceCm: round1(hasDist ? rand(20, 39.9) : rand(45, 70)),
    angleDeg: round1(hasAngle ? rand(15.5, 35) : rand(2, 12)),
    violationType,
    durationSec: randInt(30, 180),
    alerted: true,
  };
}

async function main() {
  await mongoose.connect(MONGO_URI);
  if (reset) {
    const del = await Event.deleteMany({ userId });
    console.log(`Đã xoá ${del.deletedCount} sự kiện cũ của "${userId}"`);
  }

  const local = new Date(Date.now() + 7 * 3600 * 1000); // giờ VN
  const y = local.getUTCFullYear(), m = local.getUTCMonth(), d = local.getUTCDate();
  const docs = [];

  for (let k = 0; k < DAYS; k++) {
    for (const h of HOURS) {
      const n = randInt(0, 3);
      for (let i = 0; i < n; i++) {
        // h giờ VN -> UTC: trừ 7
        const ts = new Date(Date.UTC(y, m, d - k, h - 7, randInt(0, 59), randInt(0, 59)));
        if (ts.getTime() <= Date.now()) docs.push(makeEvent(ts));
      }
    }
  }

  await Event.insertMany(docs);
  console.log(`Đã thêm ${docs.length} sự kiện giả cho user "${userId}"`);
  await mongoose.disconnect();
}

main().catch((e) => { console.error(e); process.exit(1); });
