// ESP32-S3: MPR121 touch + VL53L5CX distance + INMP441 audio -> UDP.
#include <WiFi.h>
#include <WiFiUdp.h>
#include <Wire.h>
#include <Adafruit_MPR121.h>
#include <SparkFun_VL53L5CX_Library.h>
#include "driver/i2s.h"

constexpr char WIFI_SSID[] = "YOUR_WIFI_SSID";
constexpr char WIFI_PASSWORD[] = "YOUR_WIFI_PASSWORD";
constexpr char GATEWAY_IP[] = "192.168.1.100";
constexpr uint16_t SENSOR_PORT = 27844, AUDIO_PORT = 27845;
constexpr int SDA_PIN = 8, SCL_PIN = 9, TOF_LPN = 11;
constexpr int MIC_BCLK = 4, MIC_WS = 5, MIC_DATA = 6;
constexpr uint16_t SAMPLE_RATE = 16000, CHUNK = 320;
constexpr i2s_port_t MIC_PORT = I2S_NUM_0;

struct __attribute__((packed)) AudioHeader {
  char magic[4];
  uint32_t sequence, timestampMs;
  uint16_t sampleRate, sampleCount;
};
static_assert(sizeof(AudioHeader) == 16, "MP16 header must be 16 bytes");

Adafruit_MPR121 touch;
SparkFun_VL53L5CX tof;
WiFiUDP sensorUdp, audioUdp;
bool touchReady = false, tofReady = false;
float distanceM = 3.0f, audioLevel = 0.0f;
portMUX_TYPE audioMux = portMUX_INITIALIZER_UNLOCKED;

// Keep ELE0's calibrated hysteresis and two-sample debounce.
uint16_t readTouch() {
  if (!touchReady) return 0;
  static bool active = false;
  static uint8_t pending = 0;
  int delta = (int)touch.baselineData(0) - (int)touch.filteredData(0);
  bool next = delta >= (active ? -12 : -9);
  if (next == active) pending = 0;
  else if (++pending >= 2) {
    active = next;
    pending = 0;
  }
  return (touch.touched() & 0x0FFE) | (active ? 1 : 0);
}

float readDistance() {
  VL53L5CX_ResultsData data;
  if (!tofReady || !tof.isDataReady() || !tof.getRangingData(&data)) return distanceM;
  float sum = 0;
  int count = 0;
  const int zones[] = {5, 6, 9, 10};
  for (int zone : zones) {
    int mm = data.distance_mm[zone];
    if (mm >= 80 && mm <= 4000) { sum += mm; ++count; }
  }
  if (count) distanceM = distanceM * 0.65f + sum / count / 1000.0f * 0.35f;
  return distanceM;
}

// Separate task keeps 20 ms audio packets flowing during sensor reads.
void streamAudio(void*) {
  int32_t samples[CHUNK];
  struct __attribute__((packed)) {
    AudioHeader header;
    int16_t pcm[CHUNK];
  } packet;
  uint32_t sequence = 0;
  while (true) {
    size_t bytes = 0;
    if (i2s_read(MIC_PORT, samples, sizeof(samples), &bytes, portMAX_DELAY) != ESP_OK || !bytes) continue;
    uint16_t count = bytes / sizeof(int32_t);
    double sum = 0, squares = 0;
    for (int i = 0; i < count; ++i) {
      packet.pcm[i] = samples[i] >> 16;
      float value = packet.pcm[i] / 32768.0f;
      sum += value;
      squares += value * value;
    }
    double mean = sum / count;
    float rms = sqrt(max(0.0, squares / count - mean * mean));
    float level = constrain((rms - 0.0065f) / (0.075f - 0.0065f), 0.0f, 1.0f);
    portENTER_CRITICAL(&audioMux);
    audioLevel += (level - audioLevel) * (level > audioLevel ? 0.35f : 0.12f);
    portEXIT_CRITICAL(&audioMux);
    if (WiFi.status() != WL_CONNECTED) continue;
    packet.header = {{'M', 'P', '1', '6'}, sequence++, millis(), SAMPLE_RATE, count};
    audioUdp.beginPacket(GATEWAY_IP, AUDIO_PORT);
    audioUdp.write((const uint8_t*)&packet, sizeof(AudioHeader) + count * sizeof(int16_t));
    audioUdp.endPacket();
  }
}

void startMicrophone() {
  i2s_config_t config = {};
  config.mode = (i2s_mode_t)(I2S_MODE_MASTER | I2S_MODE_RX);
  config.sample_rate = SAMPLE_RATE;
  config.bits_per_sample = I2S_BITS_PER_SAMPLE_32BIT;
  config.channel_format = I2S_CHANNEL_FMT_ONLY_LEFT; // INMP441 L/R -> GND
  config.communication_format = I2S_COMM_FORMAT_STAND_I2S;
  config.intr_alloc_flags = ESP_INTR_FLAG_LEVEL1;
  config.dma_buf_count = 4;
  config.dma_buf_len = CHUNK;
  i2s_pin_config_t pins = {};
  pins.mck_io_num = pins.data_out_num = I2S_PIN_NO_CHANGE;
  pins.bck_io_num = MIC_BCLK;
  pins.ws_io_num = MIC_WS;
  pins.data_in_num = MIC_DATA;
  if (i2s_driver_install(MIC_PORT, &config, 0, nullptr) != ESP_OK) return;
  if (i2s_set_pin(MIC_PORT, &pins) != ESP_OK) {
    i2s_driver_uninstall(MIC_PORT);
    return;
  }
  xTaskCreatePinnedToCore(streamAudio, "audio", 6144, nullptr, 2, nullptr, 0);
}

void setup() {
  pinMode(TOF_LPN, OUTPUT);
  digitalWrite(TOF_LPN, HIGH);
  Wire.begin(SDA_PIN, SCL_PIN);
  Wire.setClock(400000);
  touchReady = touch.begin(0x5A, &Wire);
  tofReady = tof.begin();
  if (tofReady) {
    tof.setResolution(16);
    tof.setRangingFrequency(15);
    tof.startRanging();
  }
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  sensorUdp.begin(0);
  audioUdp.begin(0);
  startMicrophone();
}

void loop() {
  static uint32_t lastSend = 0, sequence = 0;
  if (WiFi.status() != WL_CONNECTED || millis() - lastSend < 100) {
    delay(1);
    return;
  }
  lastSend = millis();
  uint16_t mask = readTouch();
  float distance = readDistance();
  portENTER_CRITICAL(&audioMux);
  float level = audioLevel;
  portEXIT_CRITICAL(&audioMux);
  char json[240];
  snprintf(json, sizeof(json),
    "{\"type\":\"sensor_frame\",\"seq\":%lu,\"ts_ms\":%lu,"
    "\"distance_m\":%.3f,\"touch\":%s,\"touch_mask\":%u,\"audio_rms\":%.3f}",
    (unsigned long)sequence++, (unsigned long)lastSend, distance,
    mask ? "true" : "false", (unsigned int)mask, level);
  sensorUdp.beginPacket(GATEWAY_IP, SENSOR_PORT);
  sensorUdp.write((const uint8_t*)json, strlen(json));
  sensorUdp.endPacket();
}

