const mongoose = require('mongoose');

const eventSchema = new mongoose.Schema(
  {
    userId: { type: String, required: true, trim: true },
    timestamp: { type: Date, default: Date.now },
    distanceCm: { type: Number, default: null },
    angleDeg: { type: Number, default: null },
    violationType: {
      type: String,
      enum: ['distance', 'angle', 'both'],
      required: true,
    },
    durationSec: { type: Number, required: true, min: 0 },
    alerted: { type: Boolean, default: false },
  },
  { versionKey: false }
);

eventSchema.index({ userId: 1, timestamp: -1 });

module.exports = mongoose.model('Event', eventSchema);
