/*
 * ============================================================
 * ESP32 - SMART ROOM (CUMULATIVE VERSION + ANOMALY DETECTION)
 * ============================================================
 * ✔ Tính tổng tiêu thụ (cumulative) ngay trên ESP32
 * ✔ Gửi dữ liệu mỗi 10 giây qua MQTT
 * ✔ WiFiManager: dễ dàng đổi WiFi mà không cần nạp lại code
 * ✔ Phát hiện bất thường từ dữ liệu điện/nước đã được train
 * ============================================================
 */

#include <WiFi.h>
#include <PubSubClient.h>
#include <time.h>
#include <math.h>
#include <ESPmDNS.h>
#include <WiFiUdp.h>
#include <WiFiManager.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <Update.h>
#include <esp_ota_ops.h>
#include <Preferences.h>
#include "mbedtls/sha256.h"
#include "anomaly_rules.h"   // File AI đã train

// Include auto-generated version from OTA build system
#if __has_include("firmware_version.h")
  #include "firmware_version.h"
#else
  #ifndef FIRMWARE_VERSION
    #define FIRMWARE_VERSION "v0.0.0.1"
  #endif
#endif

// ================= CONFIG =================
// Select environment: 0 = dev (config.dev.h), 1 = prod (config.prod.h)
#define USE_PROD 0

#if USE_PROD
  #include "config.prod.h"
#else
  #include "config.dev.h"
#endif

const char* MQTT_SERVER = MQTT_HOST;
// MQTT_PORT is already #defined by the header as an int literal — PubSubClient accepts int
#if USE_PROD
const char* MQTT_USERNAME = MQTT_USER;
const char* MQTT_PASSWORD = MQTT_PASS;
#endif

const char* NTP_SERVER = "pool.ntp.org";
const long  GMT_OFFSET = 7 * 3600;

const unsigned long SEND_INTERVAL = 10000;
const uint16_t DISCOVERY_PORT = 9000;
const char* DISCOVERY_PROBE = "DISCOVER_MY_SERVER";

// ===== BOOT BUTTON SETUP =====
const int GPIO_BOOT = 0;
const unsigned long BOOT_PRESS_DURATION = 3000; // 3 seconds
unsigned long bootPressStartMs = 0;
bool bootPressed = false;

// ==========================================

WiFiClient espClient;
PubSubClient mqttClient(espClient);
WiFiUDP discoveryUdp;
String mqttHost;

// ===== ANOMALY FILTER =====
enum SystemState {
    STATE_IDLE,
    STATE_TRANSIENT,
    STATE_ACTIVE
};

class AnomalyFilter {
private:
    SystemState currentState = STATE_IDLE;
    unsigned long transientStartTime = 0;
    
    const unsigned long TRANSIENT_COOLDOWN_MS = 10000; // 10s cooldown.
    const float BIG_DELTA_THRESHOLD = 0.001; // ~360W. 10s @ 360W = 0.001 kWh
    
    int anomalyScore = 0;
    const int MAX_SCORE = 20;
    const int TRIGGER_THRESHOLD = 5; // Start flagging anomaly after sustained hits
    
    float lastValue = 0.0;

public:
    struct AlertData {
        bool triggerMQTT;
        SystemState state;
        float confidence;
        int sustainedDuration;
        int currentScore;
    };

    AlertData process(float currentValue, bool isOcsvmAnomaly) {
        unsigned long now = millis();
        AlertData response = {false, currentState, 0.0, 0, anomalyScore};

        // 1. Detect steep changes using delta
        float delta = abs(currentValue - lastValue);
        if (delta > BIG_DELTA_THRESHOLD) {
            currentState = STATE_TRANSIENT;
            transientStartTime = now;
            anomalyScore = 0; // Reset bucket on state change
        }
        lastValue = currentValue;

        // 2. Transients Cooldown
        if (currentState == STATE_TRANSIENT) {
            if (now - transientStartTime > TRANSIENT_COOLDOWN_MS) {
                currentState = currentValue > BIG_DELTA_THRESHOLD ? STATE_ACTIVE : STATE_IDLE;
            } else {
                response.state = currentState;
                response.currentScore = anomalyScore;
                return response; 
            }
        }

        // 3. Leaky Bucket Logic
        if (isOcsvmAnomaly) {
            anomalyScore = min(anomalyScore + 3, MAX_SCORE); 
        } else {
            anomalyScore = max(anomalyScore - 1, 0);         
        }

        // 4. Trigger Check
        if (anomalyScore >= TRIGGER_THRESHOLD) {
            response.triggerMQTT = true;
            response.confidence = (float)anomalyScore / MAX_SCORE;
            response.sustainedDuration = anomalyScore;
        }

        response.state = currentState;
        response.currentScore = anomalyScore;
        return response;
    }
};

AnomalyFilter anomalyFilter;
float emaElectricity = 0.0f;
float emaWater = 0.0f;
bool emaInitialized = false;
int anomalySamples = 0;

// ===== NVS EMA PERSISTENCE =====
Preferences nvsPrefs;
static unsigned long lastNvsSaveMs = 0;
const unsigned long NVS_SAVE_INTERVAL_MS = 60000; // save EMA state every 60s

void ema_nvs_save() {
    nvsPrefs.begin("anomaly", false);
    nvsPrefs.putFloat("ema_e", emaElectricity);
    nvsPrefs.putFloat("ema_w", emaWater);
    nvsPrefs.putInt("samples", anomalySamples);
    nvsPrefs.end();
}

void ema_nvs_load() {
    nvsPrefs.begin("anomaly", true);
    if (nvsPrefs.isKey("samples")) {
        emaElectricity = nvsPrefs.getFloat("ema_e", 0.0f);
        emaWater       = nvsPrefs.getFloat("ema_w", 0.0f);
        anomalySamples = nvsPrefs.getInt("samples", 0);
        emaInitialized = (anomalySamples > 0);
        // Validate against NaN/Inf from NVS corruption
        if (isnan(emaElectricity) || isinf(emaElectricity) ||
            isnan(emaWater)       || isinf(emaWater)) {
            Serial.println("[NVS] Corrupt EMA values — resetting");
            emaElectricity = 0.0f; emaWater = 0.0f;
            anomalySamples = 0; emaInitialized = false;
        } else {
            Serial.printf("[NVS] Loaded EMA: e=%.6f w=%.4f samples=%d\n",
                          emaElectricity, emaWater, anomalySamples);
        }
    } else {
        Serial.println("[NVS] No saved EMA, starting fresh");
    }
    nvsPrefs.end();
}

// ===== DEVICE STATE =====
struct Device {
    bool active;
    unsigned long endMs;
};

Device hairDryer  = {false, 0};
Device iron       = {false, 0};
Device toilet     = {false, 0};
Device laundry    = {false, 0};
Device riceCooker = {false, 0};
Device kettle     = {false, 0};

unsigned long lastSendMs = 0;
unsigned long lastCalcMs = 0;

// Tổng tiêu thụ (cumulative)
float totalElectricity = 0.0;  // kWh
float totalWater = 0.0;        // L

// ===== RANDOM =====
float randf(float a, float b) {
    return a + (random(0, 10000) / 10000.0) * (b - a);
}

// ===== TIME =====
int getHour() {
    struct tm t;
    if (!getLocalTime(&t)) return 0;
    return t.tm_hour;
}
int getMinute() {
    struct tm t;
    if (!getLocalTime(&t)) return 0;
    return t.tm_min;
}

// ===== HELPER =====
bool inRange(int h, int m, int h1, int m1, int h2, int m2) {
    int cur = h * 60 + m;
    int s = h1 * 60 + m1;
    int e = h2 * 60 + m2;
    if (s <= e) return cur >= s && cur < e;
    return cur >= s || cur < e;
}

// ===== UPDATE DEVICE =====
void updateDevices(int h, int m) {
    unsigned long now = millis();

    if (h == 11 && m == 30) {
        riceCooker.active = true;
        riceCooker.endMs = now + 30UL * 60000;
    }
    if (h == 18 && m == 30) {
        riceCooker.active = true;
        riceCooker.endMs = now + 30UL * 60000;
    }
    if (riceCooker.active && now > riceCooker.endMs) riceCooker.active = false;

    if ((h == 6 && m == 30) || (h == 11 && m == 0) || (h == 21 && m == 0)) {
        kettle.active = true;
        kettle.endMs = now + 5UL * 60000;
    }
    if (kettle.active && now > kettle.endMs) kettle.active = false;

    if (h == 21 && m == 15) {
        hairDryer.active = true;
        hairDryer.endMs = now + 10UL * 60000;
    }
    if (hairDryer.active && now > hairDryer.endMs) hairDryer.active = false;

    if (h == 10 && m == 0) {
        iron.active = true;
        iron.endMs = now + 15UL * 60000;
    }
    if (iron.active && now > iron.endMs) iron.active = false;

    if (!toilet.active && random(0, 1000) < 1) {
        toilet.active = true;
        toilet.endMs = now + 15000;
    }
    if (toilet.active && now > toilet.endMs) toilet.active = false;

    if (h == 8 && m == 0) {
        laundry.active = true;
        laundry.endMs = now + 10UL * 60000;
    }
    if (laundry.active && now > laundry.endMs) laundry.active = false;
}

// ===== CALC ELECTRICITY =====
float calcElec(int h, int m) {
    unsigned long now = millis();
    float dt = (now - lastCalcMs) / 1000.0;
    lastCalcMs = now;

    float power = 0;

    static bool fridgeOn = false;
    static unsigned long fridgeTimer = 0;

    if (fridgeOn && now - fridgeTimer > 10 * 60 * 1000) {
        fridgeOn = false;
        fridgeTimer = now;
    }
    if (!fridgeOn && now - fridgeTimer > 15 * 60 * 1000) {
        fridgeOn = true;
        fridgeTimer = now;
    }
    power += fridgeOn ? 120 : 5;

    if (inRange(h, m, 20, 0, 5, 0)) power += 60;
    if (inRange(h, m, 18, 0, 23, 0)) power += 40;

    if (riceCooker.active) {
        unsigned long remain = riceCooker.endMs - now;
        if (remain > 15 * 60000) power += 700;
        else power += 50;
    }

    if (kettle.active) power += 1800;
    if (inRange(h, m, 22, 0, 1, 0)) power += 60;
    if (hairDryer.active) power += 1500;
    if (iron.active) power += 1100;

    power *= (1.0 + randf(-0.03, 0.03));

    return power * dt / 3600000.0; // kWh delta
}

// ===== WATER =====
float calcWater(int h, int m) {
    float w = 0;

    if (h == 7 && m < 10) w += randf(1.5, 1.8);
    if (h == 6 && m >= 30 && m < 33) w += randf(0.3, 0.4);
    if (h == 22 && m >= 30 && m < 33) w += randf(0.2, 0.3);
    if (toilet.active) w += randf(4, 6);
    if (laundry.active) w += randf(0.7, 1.0);

    return w; // delta
}

// ===== WIFI (sử dụng WiFiManager) =====
void setup_wifi() {
    WiFiManager wm;
    wm.setConfigPortalTimeout(180); // 3 min timeout — restart if no user configures
    // Tự động kết nối với cấu hình đã lưu; nếu không có thì mở AP "ESP32-Setup"
    bool connected = wm.autoConnect("ESP32-Setup", "12345678");
    if (!connected) {
        Serial.println("WiFi connection failed, restarting...");
        ESP.restart();
    }
    Serial.println("WiFi connected successfully");
}

// ===== WIFI RECONFIGURE (khi nhấn boot button 3s) =====
void reconfigure_wifi() {
    Serial.println("\n[BOOT BUTTON] Reconfiguring WiFi...");

    // Ngắt kết nối hiện tại
    WiFi.disconnect(true);
    delay(500);

    WiFiManager wm;
    wm.resetSettings();

    Serial.println("[BOOT] Starting config portal: ESP32-Setup");
    bool connected = wm.startConfigPortal("ESP32-Setup", "12345678");

    if (!connected) {
        Serial.println("Failed to configure WiFi, restarting...");
        ESP.restart();
    }

    Serial.println("WiFi reconfigured successfully");
}

String parseIpFromDiscoveryResponse(const String& payload) {
    int ipKey = payload.indexOf("\"ip\"");
    if (ipKey < 0) return "";

    int firstQuote = payload.indexOf('"', ipKey + 4);
    if (firstQuote < 0) return "";

    int secondQuote = payload.indexOf('"', firstQuote + 1);
    if (secondQuote < 0) return "";

    return payload.substring(firstQuote + 1, secondQuote);
}

String discoverBrokerViaMdns() {
    // mDNS queryService works but IP access API varies across ESP32 core versions.
    // Try queryHost approach as fallback.
    IPAddress ip = MDNS.queryHost("mqtt-broker");
    if (ip != IPAddress()) return ip.toString();
    return "";
}

String discoverBrokerViaUdp() {
    discoveryUdp.stop();
    if (!discoveryUdp.begin(0)) return "";

    discoveryUdp.beginPacket("255.255.255.255", DISCOVERY_PORT);
    discoveryUdp.write((const uint8_t*)DISCOVERY_PROBE, strlen(DISCOVERY_PROBE));
    discoveryUdp.endPacket();

    unsigned long startMs = millis();
    while (millis() - startMs < 1500) {
        int packetSize = discoveryUdp.parsePacket();
        if (packetSize > 0) {
            char buffer[128];
            int len = discoveryUdp.read(buffer, sizeof(buffer) - 1);
            if (len <= 0) break;

            buffer[len] = '\0';
            String ip = parseIpFromDiscoveryResponse(String(buffer));
            if (ip.length() > 0) {
                discoveryUdp.stop();
                return ip;
            }
        }
        delay(50);
    }

    discoveryUdp.stop();
    return "";
}

String discoverBroker() {
    String host = discoverBrokerViaMdns();
    if (host.length() > 0) return host;

    host = discoverBrokerViaUdp();
    if (host.length() > 0) return host;

    return String(MQTT_HOST);
}

String resolveMqttHost() {
#if USE_PROD
    return String(MQTT_HOST);
#else
    return discoverBroker();
#endif
}

// ===== OTA =====
static String ota_current_version = String(FIRMWARE_VERSION);
static String ota_deployment_id = "";
static String ota_target_version = "";

void otaPublishStatus(const char* phase, const char* status, int progress, const char* message) {
    char topic[96];
    snprintf(topic, sizeof(topic), "device/%s/ota/status", DEVICE_ID);

    StaticJsonDocument<384> doc;
    doc["deployment_id"] = ota_deployment_id;
    doc["device_id"] = DEVICE_ID;
    doc["status"] = status;
    doc["phase"] = phase;
    doc["progress"] = progress;
    doc["version"] = ota_target_version.length() ? ota_target_version : ota_current_version;
    if (message) doc["message"] = message;
    doc["ts"] = (long) time(nullptr);

    char buf[384];
    size_t n = serializeJson(doc, buf, sizeof(buf));
    if (mqttClient.connected()) {
        mqttClient.publish(topic, (const uint8_t*)buf, n, false);
    }
    Serial.printf("[OTA] %s/%s progress=%d msg=%s\n", phase, status, progress, message ? message : "");
}

static int compareVersionStrings(const String& a, const String& b) {
    // Lexical compare after stripping optional leading 'v'
    String la = a.startsWith("v") ? a.substring(1) : a;
    String lb = b.startsWith("v") ? b.substring(1) : b;
    if (la == lb) return 0;
    return (la > lb) ? 1 : -1;
}

// Decode a 64-char hex SHA-256 string into 32 bytes. Returns false on bad input.
static bool _sha256HexToBytes(const char* hex, uint8_t out[32]) {
    auto hv = [](char c) -> int8_t {
        if (c >= '0' && c <= '9') return c - '0';
        if (c >= 'a' && c <= 'f') return c - 'a' + 10;
        if (c >= 'A' && c <= 'F') return c - 'A' + 10;
        return -1;
    };
    for (int i = 0; i < 32; i++) {
        int8_t hi = hv(hex[i * 2]);
        int8_t lo = hv(hex[i * 2 + 1]);
        if (hi < 0 || lo < 0) return false;
        out[i] = (uint8_t)((hi << 4) | lo);
    }
    return true;
}

void performOTA(const String& url, const String& version, const String& checksum) {
    ota_target_version = version;

    if (compareVersionStrings(version, ota_current_version) <= 0) {
        otaPublishStatus("verify", "fail", 0, "version not newer");
        return;
    }

    otaPublishStatus("download", "progress", 0, "connecting");

    WiFiClient otaClient;
    HTTPClient http;
    http.begin(otaClient, url);
    int httpCode = http.GET();
    if (httpCode != HTTP_CODE_OK) {
        http.end();
        char msg[32];
        snprintf(msg, sizeof(msg), "HTTP %d", httpCode);
        otaPublishStatus("download", "fail", 0, msg);
        return;
    }

    int contentLen = (int)http.getSize();
    if (contentLen <= 0) {
        http.end();
        otaPublishStatus("download", "fail", 0, "no content-length");
        return;
    }

    if (!Update.begin(contentLen)) {
        http.end();
        otaPublishStatus("flash", "fail", 0, "no partition space");
        return;
    }

    WiFiClient* stream = http.getStreamPtr();
    mbedtls_sha256_context sha256;
    mbedtls_sha256_init(&sha256);
    mbedtls_sha256_starts(&sha256, 0); // 0 = SHA-256

    uint8_t buf[512];
    int written = 0;
    int lastPct  = -1;
    unsigned long dlStart = millis();
    const unsigned long DL_TIMEOUT_MS = 60000UL; // 60s hard deadline

    while (written < contentLen) {
        if (millis() - dlStart > DL_TIMEOUT_MS) {
            http.end();
            Update.abort();
            otaPublishStatus("download", "fail", 0, "stream timeout");
            return;
        }
        size_t avail = stream->available();
        if (avail > 0) {
            size_t toRead = min(avail, sizeof(buf));
            toRead = min(toRead, (size_t)(contentLen - written));
            int n = stream->readBytes(buf, toRead);
            if (n > 0) {
                size_t wr = Update.write(buf, n);
                if ((int)wr != n) {
                    http.end();
                    Update.abort();
                    otaPublishStatus("flash", "fail", 0, "flash write error");
                    return;
                }
                mbedtls_sha256_update(&sha256, buf, n);
                written += n;
                int pct = (100 * written) / contentLen;
                if (pct != lastPct && pct % 10 == 0) {
                    otaPublishStatus("download", "progress", pct, nullptr);
                    lastPct = pct;
                }
            }
        } else if (!http.connected()) {
            break;
        } else {
            delay(1);
        }
    }
    http.end();

    uint8_t hash[32];
    mbedtls_sha256_finish(&sha256, hash);
    mbedtls_sha256_free(&sha256);

    if (written != contentLen) {
        Update.abort();
        otaPublishStatus("download", "fail", 0, "incomplete download");
        return;
    }

    // Verify SHA-256 when backend provides a 64-char hex checksum
    if (checksum.length() == 64) {
        uint8_t expected[32];
        if (!_sha256HexToBytes(checksum.c_str(), expected) ||
            memcmp(hash, expected, 32) != 0) {
            Update.abort();
            // Include actual hash in message to help debug mismatches
            char hashHex[65];
            for (int i = 0; i < 32; i++) snprintf(hashHex + i * 2, 3, "%02x", hash[i]);
            hashHex[64] = '\0';
            char msg[80];
            snprintf(msg, sizeof(msg), "sha256 mismatch: got %.16s...", hashHex);
            otaPublishStatus("verify", "fail", 0, msg);
            return;
        }
    }
    otaPublishStatus("verify", "progress", 100, "sha256 ok");

    if (!Update.end(true)) {
        int errCode = Update.getError();
        const char* errStr = Update.errorString();
        
        const esp_partition_t* running = esp_ota_get_running_partition();
        const esp_partition_t* next = esp_ota_get_next_update_partition(NULL);
        
        char msg[256];
        snprintf(msg, sizeof(msg), "err=%d %s. P: run=%s(%dk) next=%s(%dk) bin=%dk", 
                 errCode, errStr,
                 running ? running->label : "null", running ? running->size/1024 : 0,
                 next ? next->label : "null", next ? next->size/1024 : 0,
                 contentLen/1024);
                 
        otaPublishStatus("flash", "fail", 0, msg);
        Serial.printf("[OTA ERROR] %s\n", msg);
        return;
    }

    otaPublishStatus("flash", "progress", 100, "flash complete");
    otaPublishStatus("reboot", "success", 100, "rebooting");

    ema_nvs_save(); // persist EMA state so warm-up resumes after reboot
    delay(500);
    ESP.restart();
}

void onMqttMessage(char* topic, byte* payload, unsigned int length) {
    String t(topic);
    String expected = String("device/") + DEVICE_ID + "/ota/command";
    if (t != expected) return;

    StaticJsonDocument<1024> doc;
    DeserializationError err = deserializeJson(doc, payload, length);
    if (err) {
        otaPublishStatus("verify", "fail", 0, "invalid json");
        return;
    }
    const char* cmd = doc["cmd"] | "";
    const char* url = doc["url"] | "";
    const char* version = doc["version"] | "";
    const char* checksum = doc["checksum"] | "";
    const char* depId = doc["deployment_id"] | "";

    if (strcmp(cmd, "update") != 0 || !url[0] || !version[0]) {
        otaPublishStatus("verify", "fail", 0, "missing fields");
        return;
    }

    ota_deployment_id = String(depId);
    performOTA(String(url), String(version), String(checksum));
}

// ===== MQTT =====
unsigned long lastMqttAttemptMs = 0;
const unsigned long MQTT_RETRY_INTERVAL = 5000; // 5s between retries

void mqtt_connect() {
    if (millis() - lastMqttAttemptMs < MQTT_RETRY_INTERVAL) return;
    lastMqttAttemptMs = millis();

    // Re-resolve broker IP in case the server booted after the ESP32
    mqttHost = resolveMqttHost();
    mqttClient.setServer(mqttHost.c_str(), MQTT_PORT);

    mqttClient.setCallback(onMqttMessage);
    mqttClient.setBufferSize(2048);

    #if USE_PROD
    bool ok = mqttClient.connect(DEVICE_ID, MQTT_USERNAME, MQTT_PASSWORD);
    #else
    bool ok = mqttClient.connect(DEVICE_ID);
    #endif

    if (ok) {
        char otaTopic[96];
        snprintf(otaTopic, sizeof(otaTopic), "device/%s/ota/command", DEVICE_ID);
        mqttClient.subscribe(otaTopic);
        Serial.printf("[MQTT] connected & subscribed %s\n", otaTopic);
        otaPublishStatus("boot", "online", 0, ota_current_version.c_str());
        esp_ota_mark_app_valid_cancel_rollback();
        Serial.println("[OTA] Marked app as valid — rollback cancelled");
    } else {
        Serial.printf("[MQTT] connect failed (host: %s), retrying in 5s...\n", mqttHost.c_str());
    }
}

// ===== SETUP =====
void setup() {
    Serial.begin(115200);

    // Cấu hình nút boot (GPIO 0 cần pull-up nội)
    pinMode(GPIO_BOOT, INPUT_PULLUP);

    randomSeed(analogRead(34));

    ema_nvs_load(); // restore EMA state from NVS (skips warm-up if state was saved)

    setup_wifi();          // Gọi WiFiManager
    MDNS.begin(DEVICE_ID);
    configTime(GMT_OFFSET, 0, NTP_SERVER);

    mqttHost = resolveMqttHost();
    mqttClient.setServer(mqttHost.c_str(), MQTT_PORT);

    lastCalcMs = millis();
}

// ===== CHECK BOOT BUTTON =====
void checkBootButton() {
    unsigned long now = millis();
    int bootButtonState = digitalRead(GPIO_BOOT);

    // Nút boot LOW khi nhấn
    if (bootButtonState == LOW) {
        if (!bootPressed) {
            // Mới bắt đầu nhấn
            bootPressed = true;
            bootPressStartMs = now;
            Serial.println("[BOOT] Button pressed...");
        } else {
            // Đang nhấn, kiểm tra thời gian
            unsigned long pressDuration = now - bootPressStartMs;
            if (pressDuration >= BOOT_PRESS_DURATION) {
                Serial.printf("[BOOT] Button held for %lu ms, triggering WiFi reconfigure\n", pressDuration);
                mqttClient.disconnect();
                delay(500);
                reconfigure_wifi();
                bootPressed = false;
            }
        }
    } else {
        // Nút được thả
        if (bootPressed) {
            unsigned long pressDuration = now - bootPressStartMs;
            Serial.printf("[BOOT] Button released after %lu ms\n", pressDuration);
            bootPressed = false;
        }
    }
}

// ===== LOOP =====
void loop() {
    // Kiểm tra nút boot
    checkBootButton();

    if (!mqttClient.connected()) mqtt_connect();
    mqttClient.loop();

    unsigned long now = millis();

    // Periodic NVS save so EMA state survives unexpected reboot
    if (emaInitialized && now - lastNvsSaveMs >= NVS_SAVE_INTERVAL_MS) {
        ema_nvs_save();
        lastNvsSaveMs = now;
    }

    if (now - lastSendMs < SEND_INTERVAL) return;
    lastSendMs = now;

    int h = getHour();
    int m = getMinute();

    updateDevices(h, m);

    float elec_delta = calcElec(h, m);
    float water_delta = calcWater(h, m);

    // CỘNG DỒN TỔNG
    if (elec_delta > 0) totalElectricity += elec_delta;
    if (water_delta > 0) totalWater += water_delta;

    if (!emaInitialized) {
        emaElectricity = elec_delta;
        emaWater = water_delta;
        emaInitialized = true;
    } else {
        emaElectricity = anomalyUpdateEMA(emaElectricity, elec_delta);
        emaWater = anomalyUpdateEMA(emaWater, water_delta);
    }

    anomalySamples++;
    bool raw_anomaly = false;
    if (anomalySamples > ANOMALY_WARMUP_SAMPLES) {
        raw_anomaly = detectAnomaly(elec_delta, water_delta, emaElectricity, emaWater, h);
    }
    
    // LỌC BẤT THƯỜNG QUA STATE MACHINE (Leaky Bucket)
    AnomalyFilter::AlertData alert = anomalyFilter.process(elec_delta, raw_anomaly);

    // XUẤT RA JSON PAYLOAD
    char msg_id[32];
    sprintf(msg_id, "msg-%lu-%d", millis(), random(1000, 9999));

    time_t nowTime;
    time(&nowTime);

    char stateStr[12];
    if (alert.state == STATE_IDLE) strcpy(stateStr, "IDLE");
    else if (alert.state == STATE_TRANSIENT) strcpy(stateStr, "TRANSIENT");
    else strcpy(stateStr, "ACTIVE");

    const int anomalyConfidence = (int)roundf(alert.confidence * 100.0f);
    char jsonBuf[512];
    snprintf(jsonBuf, sizeof(jsonBuf), 
        "{\"device_id\":\"%s\",\"message_id\":\"%s\",\"timestamp\":%ld,\"electricity_delta\":%.6f,\"water_delta\":%.2f,\"electricity_total\":%.6f,\"water_total\":%.2f,\"anomaly\":{\"active\":%s,\"class\":\"%s\",\"score\":%d,\"confidence\":%d,\"triggered\":%s}}",
        DEVICE_ID, msg_id, (long)nowTime, elec_delta, water_delta, totalElectricity, totalWater,
        raw_anomaly ? "true" : "false", stateStr, alert.currentScore, anomalyConfidence, alert.triggerMQTT ? "true" : "false");

    char topicBuf[96];
    snprintf(topicBuf, sizeof(topicBuf), "%s/sensor/data", DEVICE_ID);

    mqttClient.publish(topicBuf, jsonBuf);

    Serial.printf("[%02d:%02d] SEND JSON: %s\n", h, m, jsonBuf);
}
