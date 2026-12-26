#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <DHT.h>
#include <time.h>

const char* WIFI_SSID     = "SEU_WIFI";
const char* WIFI_PASSWORD = "SUA_SENHA";
const char* API_URL       = "http://192.168.1.50:8000/api/leituras";

const char* DEVICE_ID     = "esp32-bancada-01";
const char* ROOM_ID       = "BlocoA-Sala204";
const int SCHEDULED_CLASS = 1;
const unsigned long INTERVAL_MS = 5000;

#define PIR_PIN 27
#define DHT_PIN 4
#define DHT_TYPE DHT22
#define LDR_PIN 34
#define ACTUATOR_PIN 26

DHT dht(DHT_PIN, DHT_TYPE);
unsigned long lastSend = 0;

void connectWiFi() {
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 40) {
    delay(500);
    attempts++;
  }
}

void syncNTP() {
  configTime(-3 * 3600, 0, "pool.ntp.org", "time.nist.gov");
  struct tm timeinfo;
  int tries = 0;
  while (!getLocalTime(&timeinfo) && tries < 20) {
    delay(500);
    tries++;
  }
}

String getIsoTimestamp() {
  struct tm timeinfo;
  if (!getLocalTime(&timeinfo)) {
    return "2026-12-01T12:00:00";
  }
  char buf[25];
  strftime(buf, sizeof(buf), "%Y-%m-%dT%H:%M:%S", &timeinfo);
  return String(buf);
}

void applyActuator(bool relayOn, const char* hvacMode) {
  digitalWrite(ACTUATOR_PIN, relayOn ? HIGH : LOW);
  Serial.print("Atuador -> relay_on=");
  Serial.print(relayOn ? "true" : "false");
  Serial.print(" | modo=");
  Serial.println(hvacMode);
}

void setup() {
  Serial.begin(115200);
  pinMode(PIR_PIN, INPUT);
  pinMode(ACTUATOR_PIN, OUTPUT);
  digitalWrite(ACTUATOR_PIN, LOW);
  analogReadResolution(12);
  dht.begin();

  connectWiFi();
  syncNTP();
}

void loop() {
  if (millis() - lastSend < INTERVAL_MS) {
    return;
  }
  lastSend = millis();

  if (WiFi.status() != WL_CONNECTED) {
    connectWiFi();
    return;
  }

  float humidity = dht.readHumidity();
  float temperature = dht.readTemperature();
  if (isnan(humidity) || isnan(temperature)) {
    Serial.println("Falha na leitura do DHT22.");
    return;
  }

  int pirMotion = digitalRead(PIR_PIN);
  int rawLdr = analogRead(LDR_PIN);
  float lightLux = (rawLdr / 4095.0f) * 600.0f;
  float co2Est = (pirMotion == 1) ? 780.0f : 430.0f;

  JsonDocument reqDoc;
  reqDoc["timestamp"] = getIsoTimestamp();
  reqDoc["device_id"] = DEVICE_ID;
  reqDoc["room_id"] = ROOM_ID;
  reqDoc["temperature"] = serialized(String(temperature, 2));
  reqDoc["humidity"] = serialized(String(humidity, 2));
  reqDoc["light"] = serialized(String(lightLux, 1));
  reqDoc["co2"] = serialized(String(co2Est, 1));
  reqDoc["pir_motion"] = pirMotion;
  reqDoc["scheduled_class"] = SCHEDULED_CLASS;

  String body;
  serializeJson(reqDoc, body);

  HTTPClient http;
  http.begin(API_URL);
  http.addHeader("Content-Type", "application/json");
  int httpCode = http.POST(body);

  if (httpCode == 200) {
    String respStr = http.getString();
    JsonDocument resDoc;
    DeserializationError err = deserializeJson(resDoc, respStr);
    if (!err && resDoc["actuator"].is<JsonObject>()) {
      bool relayOn = resDoc["actuator"]["relay_on"] | false;
      const char* hvacMode = resDoc["actuator"]["hvac_mode"] | "UNKNOWN";
      applyActuator(relayOn, hvacMode);
    }
  } else {
    Serial.print("HTTP ");
    Serial.print(httpCode);
    Serial.print(" -> ");
    Serial.println(http.errorToString(httpCode));
  }
  http.end();
}