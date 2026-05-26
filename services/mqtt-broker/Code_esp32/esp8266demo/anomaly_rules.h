#ifndef ANOMALY_RULES_H
#define ANOMALY_RULES_H

#include <stdint.h>
#include <math.h>

// Auto-generated linear One-Class anomaly model for ESP32 edge inference.
// Feature vector:
//   x1 = electricity_delta
//   x2 = water_delta
//   x3 = fabs(electricity_delta - ema_electricity)
//   x4 = fabs(water_delta - ema_water)
//   x5 = sin(2*pi*hour/24)
//   x6 = cos(2*pi*hour/24)
//
// Warm-up guidance:
//   Ignore anomaly decisions during first ANOMALY_WARMUP_SAMPLES updates after boot
//   or after resetting EMA state.
//
// NVS persistence stub (integration example):
//   // On boot:
//   //   load ema_electricity, ema_water from NVS; if missing, init from first sample.
//   // On each accepted sample:
//   //   ema_electricity = anomalyUpdateEMA(ema_electricity, electricity_delta);
//   //   ema_water       = anomalyUpdateEMA(ema_water, water_delta);
//   //   persist both values to NVS periodically (e.g., every 30-60s) and before restart.

#define ANOMALY_FEATURE_DIM 6
#define ANOMALY_EMA_ALPHA 0.08f
#define ANOMALY_WARMUP_SAMPLES 38

static const float ANOMALY_W[ANOMALY_FEATURE_DIM] = {
    -0.898877795f, 0.00524054679f, 0.268397478f, -0.0015883277f, 0.00221541566f, 0.00534848654f
};

static const float ANOMALY_BIAS = -0.00305582916f;

// anomaly_score = (-linear_score) + ANOMALY_SCORE_OFFSET
static const float ANOMALY_SCORE_OFFSET = 0.0223933419f;
static const float ANOMALY_THRESHOLD = 0.0226470249f;
static const float ANOMALY_SCORE_DYNAMIC_RANGE = 0.000247112573f;

static const float ANOMALY_HOUR_SIN[24] = {
    0.0f, 0.258819045f, 0.5f, 0.707106781f, 0.866025404f, 0.965925826f, 1.0f, 0.965925826f, 0.866025404f, 0.707106781f, 0.5f, 0.258819045f, 0.0f, -0.258819045f, -0.5f, -0.707106781f, -0.866025404f, -0.965925826f, -1.0f, -0.965925826f, -0.866025404f, -0.707106781f, -0.5f, -0.258819045f
};

static const float ANOMALY_HOUR_COS[24] = {
    1.0f, 0.965925826f, 0.866025404f, 0.707106781f, 0.5f, 0.258819045f, 0.0f, -0.258819045f, -0.5f, -0.707106781f, -0.866025404f, -0.965925826f, -1.0f, -0.965925826f, -0.866025404f, -0.707106781f, -0.5f, -0.258819045f, 0.0f, 0.258819045f, 0.5f, 0.707106781f, 0.866025404f, 0.965925826f
};

static inline int anomalyClampHour(int hour) {
    if (hour < 0) return 0;
    if (hour > 23) return 23;
    return hour;
}

static inline float anomalyUpdateEMA(float prev_ema, float current_value) {
    return prev_ema + (ANOMALY_EMA_ALPHA * (current_value - prev_ema));
}

static inline void anomalyBuildFeatures(
    float electricity_delta,
    float water_delta,
    float ema_electricity,
    float ema_water,
    int hour,
    float out_features[ANOMALY_FEATURE_DIM]
) {
    const int h = anomalyClampHour(hour);
    out_features[0] = electricity_delta;
    out_features[1] = water_delta;
    out_features[2] = fabsf(electricity_delta - ema_electricity);
    out_features[3] = fabsf(water_delta - ema_water);
    out_features[4] = ANOMALY_HOUR_SIN[h];
    out_features[5] = ANOMALY_HOUR_COS[h];
}

static inline float anomalyLinearScoreFromFeatures(const float x[ANOMALY_FEATURE_DIM]) {
    return (ANOMALY_W[0] * x[0]) +
           (ANOMALY_W[1] * x[1]) +
           (ANOMALY_W[2] * x[2]) +
           (ANOMALY_W[3] * x[3]) +
           (ANOMALY_W[4] * x[4]) +
           (ANOMALY_W[5] * x[5]) +
           ANOMALY_BIAS;
}

static inline float anomalyLinearScore(
    float electricity_delta,
    float water_delta,
    float ema_electricity,
    float ema_water,
    int hour
) {
    float x[ANOMALY_FEATURE_DIM];
    anomalyBuildFeatures(electricity_delta, water_delta, ema_electricity, ema_water, hour, x);
    return anomalyLinearScoreFromFeatures(x);
}

static inline float anomalyScore(
    float electricity_delta,
    float water_delta,
    float ema_electricity,
    float ema_water,
    int hour
) {
    const float linear = anomalyLinearScore(electricity_delta, water_delta, ema_electricity, ema_water, hour);
    return (-linear) + ANOMALY_SCORE_OFFSET;
}

static inline float anomalyScoreNormalized(
    float electricity_delta,
    float water_delta,
    float ema_electricity,
    float ema_water,
    int hour
) {
    const float s = anomalyScore(electricity_delta, water_delta, ema_electricity, ema_water, hour);
    const float base = ANOMALY_THRESHOLD;
    const float range = ANOMALY_SCORE_DYNAMIC_RANGE;

    if (range <= 0.0f) {
        return (s > base) ? 1.0f : 0.0f;
    }

    float n = (s - base) / range;
    if (n < 0.0f) n = 0.0f;
    if (n > 1.0f) n = 1.0f;
    return n;
}

static inline bool detectAnomaly(
    float electricity_delta,
    float water_delta,
    float ema_electricity,
    float ema_water,
    int hour
) {
    return anomalyScore(electricity_delta, water_delta, ema_electricity, ema_water, hour) > ANOMALY_THRESHOLD;
}

#endif
