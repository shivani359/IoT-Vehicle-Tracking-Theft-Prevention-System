// ESP32 Vehicle Tracker - GPS (NEO-6M) + MQTT + relay lock/unlock
// Libraries: PubSubClient, TinyGPSPlus
#include <WiFi.h>
#include <PubSubClient.h>
#include <TinyGPSPlus.h>

const char* WIFI_SSID = "Your_SSID";
const char* WIFI_PASS = "Your_Password";
const char* MQTT_HOST = "broker.hivemq.com";   // public broker: use a unique topic prefix!
const char* T_DATA = "yourname/vehicle/data";
const char* T_STATUS = "yourname/vehicle/status";
const char* T_CTRL = "yourname/vehicle/control";

#define GPS_RX 16      // ESP32 RX2  <- GPS TX
#define GPS_TX 17      // ESP32 TX2  -> GPS RX
#define RELAY_PIN 25
#define BUZZER_PIN 26
#define RELAY_ENGINE_ON LOW    // many relay boards are active-LOW: adjust to your board
#define RELAY_ENGINE_OFF HIGH
#define MAX_LOCK_SPEED_KMH 10  // safety: never cut engine while moving fast
#define PUBLISH_MS 2000

WiFiClient net; PubSubClient mqtt(net);
TinyGPSPlus gps; HardwareSerial gpsSerial(2);
bool locked = false; unsigned long lastPub = 0, lastTry = 0;

void setLock(bool lock) {
  if (lock && gps.speed.isValid() && gps.speed.kmph() > MAX_LOCK_SPEED_KMH) {
    mqtt.publish(T_STATUS, "LOCK refused: vehicle moving"); return; }
  locked = lock;
  digitalWrite(RELAY_PIN, lock ? RELAY_ENGINE_OFF : RELAY_ENGINE_ON);
  mqtt.publish(T_STATUS, lock ? "Engine Locked" : "Engine Unlocked", true);
}

void onMessage(char* topic, byte* payload, unsigned int len) {
  String m; for (unsigned i = 0; i < len; i++) m += (char)payload[i];
  m.trim(); m.toUpperCase();
  if (m == "LOCK") setLock(true); else if (m == "UNLOCK") setLock(false);
}

void ensureMqtt() {
  if (mqtt.connected() || millis() - lastTry < 5000) return;
  lastTry = millis();
  if (mqtt.connect("vehicleNode1", T_STATUS, 0, true, "Device offline")) mqtt.subscribe(T_CTRL);
}

void setup() {
  Serial.begin(115200);
  gpsSerial.begin(9600, SERIAL_8N1, GPS_RX, GPS_TX);
  pinMode(RELAY_PIN, OUTPUT); pinMode(BUZZER_PIN, OUTPUT);
  digitalWrite(RELAY_PIN, RELAY_ENGINE_ON);       // fail-safe: engine enabled at boot
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  mqtt.setServer(MQTT_HOST, 1883); mqtt.setCallback(onMessage);
}

void loop() {
  if (WiFi.status() == WL_CONNECTED) { ensureMqtt(); mqtt.loop(); }
  while (gpsSerial.available()) gps.encode(gpsSerial.read());
  // buzzer if moving while locked
  bool theft = locked && gps.speed.isValid() && gps.speed.kmph() > 5;
  digitalWrite(BUZZER_PIN, theft);
  if (millis() - lastPub >= PUBLISH_MS && gps.location.isValid() && mqtt.connected()) {
    lastPub = millis();
    char p[160];
    snprintf(p, sizeof(p), "{\"lat\":%.6f,\"lon\":%.6f,\"speed\":%.1f,\"sats\":%u,\"locked\":%s}",
      gps.location.lat(), gps.location.lng(), gps.speed.kmph(), gps.satellites.value(), locked ? "true":"false");
    mqtt.publish(T_DATA, p);
  }
}
