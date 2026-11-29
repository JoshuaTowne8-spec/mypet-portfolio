// MyPet ESP32-S3 sensor node (Arduino framework)
// Libraries: Adafruit MPR121, SparkFun VL53L5CX 4x4/8x8 ToF Imager

#include <WiFi.h>
#include <WiFiUdp.h>
#include <Wire.h>
#include <Adafruit_MPR121.h>
#include <SparkFun_VL53L5CX_Library.h>
#include "driver/i2s.h"

// Change these for the exact ESP32-S3 board and local network.
constexpr char WIFI_SSID[] = "YOUR_WIFI_SSID";
constexpr char WIFI_PASSWORD[] = "YOUR_WIFI_PASSWORD";
constexpr char GATEWAY_IP[] = "192.168.1.100";
constexpr uint16_t GATEWAY_PORT = 27844;
constexpr uint16_t GATEWAY_AUDIO_PORT = 27845;

constexpr int PIN_I2C_SDA = 8;
constexpr int PIN_I2C_SCL = 9;
constexpr int PIN_MPR121_IRQ = 7;
constexpr int PIN_TOF_INT = 10;
constexpr int PIN_TOF_LPN = 11;
constexpr int PIN_I2S_BCLK = 4;
constexpr int PIN_I2S_WS = 5;
constexpr int PIN_I2S_DATA = 6;
// Calibrated from observed ranges: idle -20..-10, touched -11..-3.
// Require two samples at -9 or above to turn on; release after returning
// below -12 for two samples, leaving hysteresis around the overlap region.
constexpr int16_t TOUCH_E0_ON_DELTA_THRESHOLD = -9;
constexpr int16_t TOUCH_E0_OFF_DELTA_THRESHOLD = -12;
constexpr uint8_t TOUCH_E0_DEBOUNCE_SAMPLES = 2;
// INMP441 enclosure calibration. AC RMS removes the microphone's DC offset;
// the wider range prevents normal room noise from saturating audio_rms.
constexpr float MIC_NOISE_FLOOR_RMS = 0.0065f;
constexpr float MIC_FULL_SCALE_RMS = 0.075f;
constexpr i2s_port_t MIC_PORT = I2S_NUM_0;
constexpr uint16_t MIC_SAMPLE_RATE = 16000;
constexpr size_t MIC_CHUNK_SAMPLES = 320; // 20 ms of 16 kHz mono PCM

struct __attribute__((packed)) AudioPacketHeader {
  char magic[4];                 // "MP16"
  uint32_t sequence;
  uint32_t timestampMs;
  uint16_t sampleRate;
  uint16_t sampleCount;
};

Adafruit_MPR121 touch;
SparkFun_VL53L5CX tof;
VL53L5CX_ResultsData tofData;
WiFiUDP udp;
WiFiUDP audioUdp;

bool touchReady = false;
bool tofReady = false;
bool tofFresh = false;
bool micReady = false;
uint16_t tofValidZones = 0;
size_t micSampleCount = 0;
float rawAudioRms = 0.0f;
float filteredAudioLevel = 0.0f;
uint32_t audioSequenceNumber = 0;
TaskHandle_t microphoneTaskHandle = nullptr;
portMUX_TYPE microphoneMux = portMUX_INITIALIZER_UNLOCKED;
bool touchEle0State = false;
uint8_t touchEle0CandidateSamples = 0;
uint32_t sequenceNumber = 0;
uint32_t lastSendMs = 0;
float filteredDistanceM = 3.0f;

void setupMicrophone() {
  i2s_config_t config = {};
  config.mode = (i2s_mode_t)(I2S_MODE_MASTER | I2S_MODE_RX);
  config.sample_rate = MIC_SAMPLE_RATE;
  config.bits_per_sample = I2S_BITS_PER_SAMPLE_32BIT;
  config.channel_format = I2S_CHANNEL_FMT_ONLY_LEFT; // INMP441 L/R tied to GND
  config.communication_format = I2S_COMM_FORMAT_STAND_I2S;
  config.intr_alloc_flags = ESP_INTR_FLAG_LEVEL1;
  config.dma_buf_count = 4;
  config.dma_buf_len = MIC_CHUNK_SAMPLES;
  config.use_apll = false;
  config.tx_desc_auto_clear = false;
  config.fixed_mclk = 0;

  i2s_pin_config_t pins = {};
  pins.mck_io_num = I2S_PIN_NO_CHANGE;
  pins.bck_io_num = PIN_I2S_BCLK;
  pins.ws_io_num = PIN_I2S_WS;
  pins.data_out_num = I2S_PIN_NO_CHANGE;
  pins.data_in_num = PIN_I2S_DATA;
  esp_err_t installResult = i2s_driver_install(MIC_PORT, &config, 0, nullptr);
  esp_err_t pinResult = installResult == ESP_OK ? i2s_set_pin(MIC_PORT, &pins) : installResult;
  micReady = installResult == ESP_OK && pinResult == ESP_OK;
  if (micReady) i2s_zero_dma_buffer(MIC_PORT);
  Serial.printf("[init] mic=%s i2s_install=%d i2s_pins=%d\n",
                micReady ? "OK" : "FAIL", (int)installResult, (int)pinResult);
}

void microphoneTask(void* parameter) {
  int32_t i2sSamples[MIC_CHUNK_SAMPLES];
  int16_t pcmSamples[MIC_CHUNK_SAMPLES];
  uint8_t packet[sizeof(AudioPacketHeader) + sizeof(pcmSamples)];

  while (true) {
    size_t bytesRead = 0;
    esp_err_t result = i2s_read(MIC_PORT, i2sSamples, sizeof(i2sSamples),
                                &bytesRead, portMAX_DELAY);
    if (result != ESP_OK || bytesRead == 0) continue;
    size_t count = min(bytesRead / sizeof(int32_t), MIC_CHUNK_SAMPLES);
    double sum = 0.0;
    double sumSquares = 0.0;
    for (size_t i = 0; i < count; ++i) {
      // INMP441 provides signed 24-bit data in a 32-bit I2S slot. Reduce it to
      // little-endian signed PCM16, the format expected by Qwen streaming ASR.
      int32_t sample24 = i2sSamples[i] >> 8;
      int32_t sample16 = sample24 >> 8;
      sample16 = constrain(sample16, -32768, 32767);
      pcmSamples[i] = (int16_t)sample16;
      float normalized = (float)pcmSamples[i] / 32768.0f;
      sum += normalized;
      sumSquares += normalized * normalized;
    }
    double mean = sum / count;
    double variance = (sumSquares / count) - (mean * mean);
    float rms = sqrt(max(0.0, variance));
    float level = constrain((rms - MIC_NOISE_FLOOR_RMS) /
                            (MIC_FULL_SCALE_RMS - MIC_NOISE_FLOOR_RMS), 0.0f, 1.0f);

    portENTER_CRITICAL(&microphoneMux);
    float alpha = level > filteredAudioLevel ? 0.35f : 0.12f;
    filteredAudioLevel += (level - filteredAudioLevel) * alpha;
    rawAudioRms = rms;
    micSampleCount = count;
    portEXIT_CRITICAL(&microphoneMux);

    if (WiFi.status() == WL_CONNECTED) {
      AudioPacketHeader header = {
        {'M', 'P', '1', '6'}, audioSequenceNumber++, millis(),
        MIC_SAMPLE_RATE, (uint16_t)count
      };
      memcpy(packet, &header, sizeof(header));
      memcpy(packet + sizeof(header), pcmSamples, count * sizeof(int16_t));
      audioUdp.beginPacket(GATEWAY_IP, GATEWAY_AUDIO_PORT);
      audioUdp.write(packet, sizeof(header) + count * sizeof(int16_t));
      audioUdp.endPacket();
    }
  }
}

void getAudioLevels(float& level, float& rawRms, size_t& sampleCount) {
  portENTER_CRITICAL(&microphoneMux);
  level = filteredAudioLevel;
  rawRms = rawAudioRms;
  sampleCount = micSampleCount;
  portEXIT_CRITICAL(&microphoneMux);
}

float readCenterDistanceM() {
  tofFresh = false;
  tofValidZones = 0;
  if (!tofReady || !tof.isDataReady()) return filteredDistanceM;
  if (!tof.getRangingData(&tofData)) return filteredDistanceM;
  tofFresh = true;
  float sumMm = 0.0f;
  int valid = 0;
  // 4x4 resolution: use the central four zones and reject invalid ranges.
  const int zones[] = {5, 6, 9, 10};
  for (int index : zones) {
    uint16_t mm = tofData.distance_mm[index];
    if (mm >= 80 && mm <= 4000) {
      sumMm += mm;
      valid++;
    }
  }
  if (valid) {
    tofValidZones = valid;
    float measured = (sumMm / valid) / 1000.0f;
    filteredDistanceM = filteredDistanceM * 0.65f + measured * 0.35f;
  }
  return filteredDistanceM;
}

void connectWifi() {
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  uint32_t started = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - started < 15000) delay(250);
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_MPR121_IRQ, INPUT_PULLUP);
  pinMode(PIN_TOF_INT, INPUT_PULLUP);
  pinMode(PIN_TOF_LPN, OUTPUT);
  digitalWrite(PIN_TOF_LPN, HIGH);

  Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL);
  Wire.setClock(400000);
  touchReady = touch.begin(0x5A, &Wire);
  tofReady = tof.begin();
  Serial.printf("[init] touch=%s tof=%s\n", touchReady ? "OK" : "FAIL", tofReady ? "OK" : "FAIL");
  if (tofReady) {
    tof.setResolution(4 * 4);
    tof.setRangingFrequency(15);
    tof.startRanging();
  }
  setupMicrophone();
  connectWifi();
  udp.begin(0);
  audioUdp.begin(0);
  if (micReady) {
    xTaskCreatePinnedToCore(microphoneTask, "inmp441_pcm", 6144, nullptr, 2,
                            &microphoneTaskHandle, 0);
  }
}

void loop() {
  if (WiFi.status() != WL_CONNECTED) connectWifi();
  if (millis() - lastSendMs < 100) return; // 10 Hz fused facts
  lastSendMs = millis();

  // Ignore the MPR121 native ELE0 bit because it can fire before our calibrated
  // raw-delta threshold. Other electrodes still use the native touch mask.
  uint16_t touchMask = touchReady ? (touch.touched() & 0x0FFE) : 0;
  // Use the observed ELE0 raw delta until the module baseline issue is fixed.
  uint16_t touchEle0Filtered = touchReady ? touch.filteredData(0) : 0;
  uint16_t touchEle0Baseline = touchReady ? touch.baselineData(0) : 0;
  int16_t touchEle0Delta = (int16_t)touchEle0Baseline - (int16_t)touchEle0Filtered;
  if (touchReady) {
    bool requestedState = touchEle0State
      ? touchEle0Delta >= TOUCH_E0_OFF_DELTA_THRESHOLD
      : touchEle0Delta >= TOUCH_E0_ON_DELTA_THRESHOLD;
    if (requestedState == touchEle0State) {
      touchEle0CandidateSamples = 0;
    } else if (++touchEle0CandidateSamples >= TOUCH_E0_DEBOUNCE_SAMPLES) {
      touchEle0State = requestedState;
      touchEle0CandidateSamples = 0;
    }
    if (touchEle0State) touchMask |= 0x0001;
  }
  bool isTouched = touchMask != 0;
  float distanceM = readCenterDistanceM();
  float audioRms = 0.0f;
  float audioRawRms = 0.0f;
  size_t audioSampleCount = 0;
  getAudioLevels(audioRms, audioRawRms, audioSampleCount);

  char json[600];
  snprintf(json, sizeof(json),
    "{\"type\":\"sensor_frame\",\"seq\":%lu,\"ts_ms\":%lu,"
    "\"distance_m\":%.3f,\"touch\":%s,\"touch_strength\":%.2f,"
    "\"touch_mask\":%u,\"touch_e0_filtered\":%u,\"touch_e0_baseline\":%u,"
    "\"touch_e0_delta\":%d,\"audio_rms\":%.3f,\"name_detected\":false,"
    "\"touch_ready\":%s,\"tof_ready\":%s,\"tof_fresh\":%s,\"tof_valid_zones\":%u,"
    "\"mic_ready\":%s,\"mic_samples\":%u,\"audio_raw_rms\":%.5f}",
    (unsigned long)sequenceNumber++, (unsigned long)millis(), distanceM,
    isTouched ? "true" : "false", isTouched ? 1.0f : 0.0f,
    touchMask, touchEle0Filtered, touchEle0Baseline, (int)touchEle0Delta, audioRms,
    touchReady ? "true" : "false", tofReady ? "true" : "false",
    tofFresh ? "true" : "false", tofValidZones,
    micReady ? "true" : "false", (unsigned int)audioSampleCount, audioRawRms);

  udp.beginPacket(GATEWAY_IP, GATEWAY_PORT);
  udp.write((const uint8_t*)json, strlen(json));
  udp.endPacket();
  Serial.println(json);
}
