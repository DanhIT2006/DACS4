require('dotenv').config();
const http = require('http');
const express = require('express');
const cors = require('cors');
const mongoose = require('mongoose');
const { Server } = require('socket.io');

const controlRoutes = require('./src/routes/control');
const eventsRoutes = require('./src/routes/events');

const MONGO_URI = process.env.MONGO_URI || 'mongodb://127.0.0.1:27017/posture_db';
const PORT = process.env.PORT || 3000;

const app = express();
app.use(cors());
app.use(express.json());

const server = http.createServer(app);
const io = new Server(server, { cors: { origin: '*' } });
app.set('io', io);

// Health check
app.get('/api/health', (req, res) => {
  res.json({
    ok: true,
    db: mongoose.connection.readyState === 1,
    time: new Date().toISOString(),
  });
});

// Gắn các route TRƯỚC middleware 404
app.use('/api/control', controlRoutes);
app.use('/api', eventsRoutes);

// 404 & Error handler
app.use((req, res) => res.status(404).json({ error: 'Không tìm thấy đường dẫn' }));

app.use((err, req, res, next) => {
  console.error(err);
  res.status(500).json({ error: 'Lỗi server' });
});

io.on('connection', (socket) => {
  console.log(`[socket] kết nối: ${socket.id}`);
  socket.on('disconnect', () => console.log(`[socket] ngắt: ${socket.id}`));
});

async function start() {
  await mongoose.connect(MONGO_URI);
  console.log('[db] đã kết nối MongoDB');
  server.listen(PORT, '0.0.0.0', () => {
    console.log(`[server] chạy tại http://0.0.0.0:${PORT}`);
  });
}

start().catch((err) => {
  console.error('[server] không khởi động được:', err.message);
  process.exit(1);
});