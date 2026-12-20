#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <DFRobotDFPlayerMini.h>

// ================= CẤU HÌNH MẠNG =================
const char* WIFI_SSID  = "Ruken";
const char* WIFI_PASS  = "09090909";
const char* SERVER_URL = "http://10.103.0.220:3000/api/control/ultrasonic"; 

// ================= ĐỊNH NGHĨA CHÂN =================
#define TRIG_PIN 5
#define ECHO_PIN 18
#define LED_WARN_PIN 25
#define DF_RX_PIN 16  
#define DF_TX_PIN 17  

HardwareSerial dfSerial(2);
DFRobotDFPlayerMini dfPlayer;
bool dfReady = false;

unsigned long lastSendMs = 0;
const unsigned long SEND_INTERVAL_MS = 700; // Gửi mỗi 0.7 giây
float minDistanceCm = 45.0;

// Đọc 1 mẫu khoảng cách (cm)
float readRawDistanceCm() {
  digitalWrite(TRIG_PIN, LOW);
  delayMicroseconds(2);
  digitalWrite(TRIG_PIN, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);

  // Timeout 25ms (~4.2m) để không treo vòng lặp nếu không có vật cản
  long duration = pulseIn(ECHO_PIN, HIGH, 25000);
  if (duration == 0) return -1.0;
  return (duration * 0.0343f) / 2.0f;
}

// Lọc trung vị 5 mẫu để loại bỏ gai nhiễu HC-SR04
float readFilteredDistanceCm() {
  float samples[5];
  int valid = 0;

  for (int i = 0; i < 5; i++) {
    float d = readRawDistanceCm();
    if (d > 3.0 && d < 300.0) {
      samples[valid++] = d;
    }
    delay(15);
  }
  if (valid == 0) return -1.0;

  // Sắp xếp tăng dần lấy giá trị giữa (median)
  for (int i = 0; i < valid - 1; i++) {
    for (int j = i + 1; j < valid; j++) {
      if (samples[j] < samples[i]) {
        float tmp = samples[i];
        samples[i] = samples[j];
        samples[j] = tmp;
      }
    }
  }
  return samples[valid / 2];
}

void connectWiFi() {
  if (WiFi.status() == WL_CONNECTED) return;
  WiFi.mode(WIFI_STA);
  WiFi.disconnect(true);
  delay(200);

  Serial.print("[WiFi] Dang ket noi ");
  Serial.println(WIFI_SSID);
  WiFi.begin(WIFI_SSID, WIFI_PASS);

  unsigned long start = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - start < 15000) {
    delay(300);
    Serial.print(".");
  }
  if (WiFi.status() == WL_CONNECTED) {
    Serial.print("\n[WiFi] Da ket noi! IP ESP32: ");
    Serial.println(WiFi.localIP());
  } else {
    Serial.println("\n[WiFi] Ket noi that bai, se thu lai...");
    WiFi.disconnect(true);
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(TRIG_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);
  pinMode(LED_WARN_PIN, OUTPUT);
  digitalWrite(LED_WARN_PIN, LOW);

  connectWiFi();

  dfSerial.begin(9600, SERIAL_8N1, DF_RX_PIN, DF_TX_PIN);
delay(1500); // Chờ DFPlayer ổn định nguồn hoàn toàn
if (dfPlayer.begin(dfSerial, false, false)) { // Tắt reset mềm
  dfReady = true;
  delay(500);
  dfPlayer.volume(25);
  delay(200);
  dfPlayer.play(1); // Tự phát thử bài 1 ngay khi vừa bật mạch
  Serial.println("[DFPlayer] San sang va dang test phat bai 1!");
}
}

void loop() {
  connectWiFi();

  if (millis() - lastSendMs < SEND_INTERVAL_MS) return;
  lastSendMs = millis();

  float dist = readFilteredDistanceCm();
  if (dist < 0) {
    Serial.println("[HC-SR04] Khong do duoc / ngoai pham vi");
    digitalWrite(LED_WARN_PIN, LOW);
    return;
  }

  // Bật đèn cảnh báo tại bàn nếu ngồi gần hơn ngưỡng cài từ App
  digitalWrite(LED_WARN_PIN, dist < minDistanceCm ? HIGH : LOW);

  if (WiFi.status() != WL_CONNECTED) return;

  HTTPClient http;
  http.begin(SERVER_URL);
  http.addHeader("Content-Type", "application/json");
  http.setTimeout(1500);

  String payload = "{\"distanceCm\":" + String(dist, 1) + "}";
  int httpCode = http.POST(payload);

  if (httpCode == 200) {
    String body = http.getString();
    JsonDocument doc;
    if (!deserializeJson(doc, body)) {
      int playTrack = doc["playTrack"] | 0;
      bool isMuted  = doc["isMuted"] | false;
      minDistanceCm = doc["minDistanceCm"] | 45.0f;

      Serial.printf("[SYNC] Dist: %.1f cm | Track: %d | dfReady: %d | Muted: %d\n",
              dist, playTrack, dfReady, isMuted);

      if (dfReady && !isMuted && playTrack > 0) {
        Serial.printf("[DFPlayer] Phat file %04d.mp3\n", playTrack);
        dfPlayer.play(playTrack);
      }
    }
  } else {
    Serial.printf("[HTTP] Loi gui du lieu: %d (kiem tra IP/Firewall port 3000)\n", httpCode);
  }

  http.end();
}