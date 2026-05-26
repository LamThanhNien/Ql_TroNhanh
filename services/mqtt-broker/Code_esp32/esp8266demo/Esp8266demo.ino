/*
 * ============================================================
 * ESP8266 - SMART ROOM (CUMULATIVE VERSION + ANOMALY DETECTION)
 * ============================================================
 * ✔ Tính tổng tiêu thụ (cumulative) ngay trên ESP8266
 * ✔ Gửi dữ liệu mỗi 10 giây qua MQTT
 * ✔ WiFiManager: dễ dàng đổi WiFi mà không cần nạp lại code
 * ✔ Phát hiện bất thường từ dữ liệu điện/nước đã được train
 * ============================================================
 */

#include <ESP8266WiFi.h>
#include <PubSubClient.h>
#include <time.h>
#include <math.h>
#include <WiFiManager.h>
#include "anomaly_rules.h"   // File AI đã train

// ================= CONFIG =================
const char* MQTT_SERVER = "esp32-sensor-server.local";
const int   MQTT_PORT   = 1883;
const char* DEVICE_ID   = "esp8266_kitchen";

const char* NTP_SERVER = "pool.ntp.org";
const long  GMT_OFFSET = 7 * 3600;

const unsigned long SEND_INTERVAL = 10000;

// ==========================================

WiFiClient espClient;
PubSubClient mqttClient(espClient);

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
    // Tự động kết nối với cấu hình đã lưu; nếu không có thì mở AP "ESP8266-Setup"
    bool connected = wm.autoConnect("ESP8266-Setup", "12345678");
    if (!connected) {
        Serial.println("WiFi connection failed, restarting...");
        ESP.restart();
    }
    Serial.println("WiFi connected successfully");
}

// ===== MQTT =====
void mqtt_connect() {
    while (!mqttClient.connected()) {
        Serial.print("Attempting MQTT connection...");
        if (mqttClient.connect(DEVICE_ID)) {
            Serial.println("connected");
        } else {
            Serial.print("failed, rc=");
            Serial.print(mqttClient.state());
            Serial.println(" try again in 2 seconds");
            delay(2000);
        }
    }
}

// ===== SETUP =====
void setup() {
    Serial.begin(115200);

    // ESP8266 chỉ có 1 chân ADC là A0
    randomSeed(analogRead(A0));

    setup_wifi();          // Gọi WiFiManager
    configTime(GMT_OFFSET, 0, NTP_SERVER);
    
    // Đợi đồng bộ thời gian
    Serial.println("Waiting for time synchronization...");
    while (!time(nullptr)) {
        delay(1000);
    }
    Serial.println("Time synchronized");

    mqttClient.setServer(MQTT_SERVER, MQTT_PORT);
    mqttClient.setBufferSize(512); // Tăng buffer cho ESP8266

    lastCalcMs = millis();
}

// ===== LOOP =====
void loop() {
    if (!mqttClient.connected()) mqtt_connect();
    mqttClient.loop();

    unsigned long now = millis();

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

    // PHÁT HIỆN BẤT THƯỜNG - SỬA: truyền đủ 5 tham số
    bool raw_anomaly = detectAnomaly(elec_delta, water_delta, totalElectricity, totalWater, h);
    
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

    char jsonBuf[350];
    snprintf(jsonBuf, sizeof(jsonBuf), 
        "{\"device_id\":\"%s\", \"message_id\":\"%s\", \"timestamp\":%ld, \"electricity_delta\":%.6f, \"water_delta\":%.2f, \"total_electricity\":%.4f, \"total_water\":%.2f, \"anomaly_score\":%d, \"anomaly_state\":\"%s\", \"is_anomaly\":%s}",
        DEVICE_ID, msg_id, (long)nowTime, elec_delta, water_delta, totalElectricity, totalWater, alert.currentScore, stateStr, alert.triggerMQTT ? "true" : "false");

    // Gửi dữ liệu qua MQTT
    if (mqttClient.publish("esp8266_kitchen/sensor/data", jsonBuf)) {
        Serial.printf("[%02d:%02d] SENT: %s\n", h, m, jsonBuf);
    } else {
        Serial.printf("[%02d:%02d] FAILED to send MQTT message, state=%d\n", h, m, mqttClient.state());
    }
}