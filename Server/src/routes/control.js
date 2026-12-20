const express = require('express');
const router = express.Router();

let systemConfig = {
  minDistanceCm: 45,
  alertDelaySec: 5,
  sedentaryLimitMin: 45,
  isMuted: false,
  calibrateRequested: false
};

let liveState = {
  postureType: 'GOOD',
  distanceCm: null,
  isPresent: false,
  sittingMinutes: 0,
  playTrack: 0,           // 0: không phát, 1: quá gần, 2: cúi cổ, 3: gù lưng, 4: đứng dậy
  lastUltrasonicAt: null,
  lastCameraAt: null
};


router.post('/ultrasonic', (req, res) => {
  const { distanceCm } = req.body;
  if (typeof distanceCm === 'number' && distanceCm > 2 && distanceCm < 400) {
    liveState.distanceCm = Math.round(distanceCm * 10) / 10;
    liveState.isPresent = distanceCm <= 120;
    liveState.lastUltrasonicAt = new Date();
  }

  // Trả về lệnh cho ESP32
  const trackToPlay = systemConfig.isMuted ? 0 : liveState.playTrack;
  liveState.playTrack = 0;

  res.json({
    ok: true,
    playTrack: trackToPlay,
    minDistanceCm: systemConfig.minDistanceCm,
    isMuted: systemConfig.isMuted
  });
});

// 2. Train_AI đồng bộ trạng thái & nhận lệnh hiệu chuẩn + khoảng cách HC-SR04
router.post('/ai-sync', (req, res) => {
  const { postureType, sittingMinutes, triggerTrack } = req.body;

  if (postureType) liveState.postureType = postureType;
  if (typeof sittingMinutes === 'number') liveState.sittingMinutes = sittingMinutes;
  if (typeof triggerTrack === 'number' && triggerTrack > 0) {
    liveState.playTrack = triggerTrack;
  }
  liveState.lastCameraAt = new Date();

  const shouldCalibrate = systemConfig.calibrateRequested;
  if (shouldCalibrate) {
    systemConfig.calibrateRequested = false; 
  }

  res.json({
    config: systemConfig,
    calibrateNow: shouldCalibrate,
    distanceCm: liveState.distanceCm,
    isPresent: liveState.isPresent
  });
});

router.get('/live', (req, res) => {
  res.json({
    live: liveState,
    config: systemConfig
  });
});

router.post('/config', (req, res) => {
  const { minDistanceCm, alertDelaySec, sedentaryLimitMin, isMuted } = req.body;
  if (typeof minDistanceCm === 'number') systemConfig.minDistanceCm = minDistanceCm;
  if (typeof alertDelaySec === 'number') systemConfig.alertDelaySec = alertDelaySec;
  if (typeof sedentaryLimitMin === 'number') systemConfig.sedentaryLimitMin = sedentaryLimitMin;
  if (typeof isMuted === 'boolean') systemConfig.isMuted = isMuted;

  res.json({ ok: true, config: systemConfig });
});

router.post('/calibrate', (req, res) => {
  systemConfig.calibrateRequested = true;
  res.json({ ok: true, message: 'Calibration requested' });
});

module.exports = router;