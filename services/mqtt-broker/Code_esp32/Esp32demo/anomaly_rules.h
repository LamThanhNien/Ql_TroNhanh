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
#define ANOMALY_TEMPORAL_WINDOW 30
#define ANOMALY_TEMPORAL_MIN_WARMUP 38
#define ANOMALY_SUSTAINED_E_THRESHOLD 0.0023391f
#define ANOMALY_SUSTAINED_MIN_SAMPLES 32
#define ANOMALY_RATIO_FLAT_MAX 1.83498748f
#define ANOMALY_RATIO_RESET 2.63498748f
#define ANOMALY_RATIO_RESET_CONSEC 3
#define ANOMALY_WATER_SUPPRESS_MAX 0.0f
#define ANOMALY_HARD_ELECTRICITY_KWH_PER_MIN 0.03f
#define ANOMALY_HARD_WATER_L_PER_MIN 3.0f
#define ANOMALY_NEW_LOAD_MIN_SAMPLES 30
#define ANOMALY_NEW_LOAD_E_MULTIPLIER 2.5f

static const float ANOMALY_W[ANOMALY_FEATURE_DIM] = {
    3.29705586f, 0.0355160623f, 10.8873458f, 0.000942799433f, 0.00124021358f, -0.00157800208f
};

static const float ANOMALY_BIAS = 0.00177251223f;

// anomaly_score = (-linear_score) + ANOMALY_SCORE_OFFSET
static const float ANOMALY_SCORE_OFFSET = 0.210184483f;
static const float ANOMALY_THRESHOLD = 0.209381344f;
static const float ANOMALY_SCORE_DYNAMIC_RANGE = 0.000211586254f;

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

typedef struct {
    float elec_hist[ANOMALY_TEMPORAL_WINDOW];
    float elec_hist_sum;
    int hist_idx;
    int hist_count;
    int sustained_count;
    int ratio_reset_hits;
    int samples_seen;
} AnomalyTemporalState;

static AnomalyTemporalState g_anomaly_temporal_state = {0};
static bool g_anomaly_suppression_enabled = true;

static inline void anomalySetSuppressionEnabled(bool enabled) {
    g_anomaly_suppression_enabled = enabled;
}

static inline bool anomalyIsSuppressionEnabled(void) {
    return g_anomaly_suppression_enabled;
}

static inline void anomalyResetTemporalState(void) {
    g_anomaly_temporal_state.elec_hist_sum = 0.0f;
    g_anomaly_temporal_state.hist_idx = 0;
    g_anomaly_temporal_state.hist_count = 0;
    g_anomaly_temporal_state.sustained_count = 0;
    g_anomaly_temporal_state.ratio_reset_hits = 0;
    g_anomaly_temporal_state.samples_seen = 0;
    for (int i = 0; i < ANOMALY_TEMPORAL_WINDOW; i++) {
        g_anomaly_temporal_state.elec_hist[i] = 0.0f;
    }
}

static inline void anomalyTemporalUpdate(float electricity_delta, float* out_roll_avg, float* out_ratio) {
    AnomalyTemporalState* st = &g_anomaly_temporal_state;

    if (st->hist_count == ANOMALY_TEMPORAL_WINDOW) {
        st->elec_hist_sum -= st->elec_hist[st->hist_idx];
    } else {
        st->hist_count += 1;
    }

    st->elec_hist[st->hist_idx] = electricity_delta;
    st->elec_hist_sum += electricity_delta;
    st->hist_idx += 1;
    if (st->hist_idx >= ANOMALY_TEMPORAL_WINDOW) st->hist_idx = 0;

    if (electricity_delta > ANOMALY_SUSTAINED_E_THRESHOLD) {
        st->sustained_count += 1;
    } else {
        st->sustained_count = 0;
    }
    st->samples_seen += 1;

    if (st->hist_count > 0) {
        *out_roll_avg = st->elec_hist_sum / (float)st->hist_count;
    } else {
        *out_roll_avg = 0.0f;
    }

    if (*out_roll_avg > 1e-9f) {
        *out_ratio = electricity_delta / *out_roll_avg;
    } else {
        *out_ratio = 1.0f;
    }

    // Hysteresis reset counter to avoid one-sample spikes resetting suppression.
    if (*out_ratio > ANOMALY_RATIO_RESET) {
        st->ratio_reset_hits += 1;
    } else {
        st->ratio_reset_hits = 0;
    }

    if (st->ratio_reset_hits >= ANOMALY_RATIO_RESET_CONSEC) {
        st->sustained_count = 0;
        st->ratio_reset_hits = 0;
    }
}

static inline bool anomalyHardViolation(float electricity_delta, float water_delta) {
    if (electricity_delta >= ANOMALY_HARD_ELECTRICITY_KWH_PER_MIN) return true;
    if (water_delta >= ANOMALY_HARD_WATER_L_PER_MIN) return true;
    return false;
}

static inline bool anomalyHardViolationNow(float electricity_delta, float water_delta) {
    return anomalyHardViolation(electricity_delta, water_delta);
}

static inline bool anomalySuppressionActive(float ratio) {
    return (g_anomaly_temporal_state.sustained_count >= ANOMALY_SUSTAINED_MIN_SAMPLES) &&
           (ratio <= ANOMALY_RATIO_FLAT_MAX);
}

static inline bool anomalyWaterSuppressionAllowed(float water_delta) {
    return water_delta <= ANOMALY_WATER_SUPPRESS_MAX;
}

static inline bool anomalyNewPersistentLoad(float electricity_delta, float roll_avg) {
    if (g_anomaly_temporal_state.samples_seen < ANOMALY_NEW_LOAD_MIN_SAMPLES) return false;
    if (g_anomaly_temporal_state.sustained_count < ANOMALY_SUSTAINED_MIN_SAMPLES) return false;
    if (roll_avg <= 1e-9f) return false;
    return electricity_delta > (ANOMALY_NEW_LOAD_E_MULTIPLIER * roll_avg);
}

static inline bool anomalyNewPersistentNow(float electricity_delta) {
    float roll_avg = 0.0f;
    if (g_anomaly_temporal_state.hist_count > 0) {
        roll_avg = g_anomaly_temporal_state.elec_hist_sum / (float)g_anomaly_temporal_state.hist_count;
    }
    return anomalyNewPersistentLoad(electricity_delta, roll_avg);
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
    float roll_avg = 0.0f;
    float ratio = 1.0f;
    anomalyTemporalUpdate(electricity_delta, &roll_avg, &ratio);

    // Hard guardrails are always active, even during warm-up.
    if (anomalyHardViolation(electricity_delta, water_delta)) {
        return true;
    }

    if (g_anomaly_temporal_state.samples_seen < ANOMALY_TEMPORAL_MIN_WARMUP) {
        return false;
    }

    const float score = anomalyScore(electricity_delta, water_delta, ema_electricity, ema_water, hour);
    if (score <= ANOMALY_THRESHOLD) {
        return false;
    }

    // New persistent load should still surface for operator review.
    if (anomalyNewPersistentLoad(electricity_delta, roll_avg)) {
        return true;
    }

    // Suppress long-running, stable high loads (e.g. AC) to reduce false positives.
    if (g_anomaly_suppression_enabled && anomalySuppressionActive(ratio) && anomalyWaterSuppressionAllowed(water_delta)) {
        return false;
    }
    return true;
}

static inline bool anomalySuppressedNow(float electricity_delta, float water_delta) {
    if (!g_anomaly_suppression_enabled) return false;
    float roll_avg = 0.0f;
    if (g_anomaly_temporal_state.hist_count > 0) {
        roll_avg = g_anomaly_temporal_state.elec_hist_sum / (float)g_anomaly_temporal_state.hist_count;
    }
    const float ratio = (roll_avg > 1e-9f) ? (electricity_delta / roll_avg) : 1.0f;
    return anomalySuppressionActive(ratio) && anomalyWaterSuppressionAllowed(water_delta);
}

#endif
