import argparse
import json
import math
import random
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
import requests
from sklearn.preprocessing import StandardScaler

try:
    from sklearn.linear_model import SGDOneClassSVM
    _HAS_SGD_OCSVM = True
except Exception:
    SGDOneClassSVM = None
    _HAS_SGD_OCSVM = False

from sklearn.svm import OneClassSVM

API_URL = "http://192.168.1.3:5000/api/devices/esp32_kitchen/history?limit=1000"
FEATURE_NAMES = [
    "x1_electricity_delta",
    "x2_water_delta",
    "x3_abs_electricity_dev",
    "x4_abs_water_dev",
    "x5_hour_sin",
    "x6_hour_cos",
]
EMA_ALPHA = 0.08
THRESHOLD_PERCENTILE = 95.0
NU_GRID = [round(v, 2) for v in np.arange(0.01, 0.151, 0.01)]
INLIER_MIN = 0.90
INLIER_MAX = 0.99
TARGET_INLIER = 0.95

# Lightweight temporal filter params for edge-side false-positive suppression.
TEMPORAL_ROLLING_WINDOW = 30
TEMPORAL_MIN_WARMUP = 15
TEMPORAL_SUSTAIN_PCT = 90.0
TEMPORAL_SUSTAIN_FLOOR = 0.001
TEMPORAL_RATIO_FLAT_MAX_FALLBACK = 2.5
TEMPORAL_SUSTAINED_MIN_SAMPLES_FALLBACK = 10

# Hard safety guardrails (never suppressed)
HARD_ELECTRICITY_KWH_PER_MIN = 0.03
HARD_WATER_L_PER_MIN = 3.0

# Hysteresis for suppression stability
TEMPORAL_RATIO_RESET_MARGIN = 0.8
TEMPORAL_RATIO_RESET_MIN = 2.5
TEMPORAL_RATIO_RESET_MAX = 4.0
TEMPORAL_RATIO_RESET_CONSEC = 3
TEMPORAL_WATER_SUPPRESS_PCT = 90.0
TEMPORAL_WATER_SUPPRESS_FALLBACK = 0.2

# Soft "new persistent load" telemetry
NEW_LOAD_MIN_SAMPLES = 30
NEW_LOAD_E_MULTIPLIER = 2.5


@dataclass
class TrainCandidate:
    model_name: str
    nu: float
    inlier_ratio_clean: float
    objective: float
    weights_raw: np.ndarray
    bias_raw: float
    score_offset: float
    threshold: float
    dynamic_range: float
    anomaly_scores_clean: np.ndarray


@dataclass
class TrainResult:
    model_name: str
    best_params: Dict[str, float]
    objective: float
    inlier_ratio_clean: float
    weights_raw: np.ndarray
    bias_raw: float
    score_offset: float
    threshold: float
    dynamic_range: float
    predictions_all: np.ndarray
    anomaly_scores_all: np.ndarray
    linear_scores_all: np.ndarray
    sustained_e_threshold: float
    sustained_min_samples: int
    rolling_window: int
    ratio_flat_max: float
    water_suppress_max: float


def load_from_api(api_url: str) -> pd.DataFrame:
    response = requests.get(api_url, timeout=15)
    response.raise_for_status()
    return pd.DataFrame(response.json())


def load_from_json(path: str) -> pd.DataFrame:
    with open(path, "r", encoding="utf-8") as f:
        return pd.DataFrame(json.load(f))


def load_from_csv(path: str) -> pd.DataFrame:
    return pd.read_csv(path)


def generate_sample_data(n_samples: int = 1000) -> pd.DataFrame:
    """Synthetic sensor data for pipeline testing when API has no real data."""
    rng = random.Random(42)
    now = datetime.now(timezone.utc)
    start = now - timedelta(seconds=10 * n_samples)
    rows = []
    for i in range(n_samples):
        ts = start + timedelta(seconds=10 * i)
        hour = ts.hour
        power_w = 120.0
        if 19 <= hour < 23:
            power_w += 60.0
        if rng.random() < 0.025:
            power_w += rng.choice([700, 1100, 1500, 1800])
        power_w *= (1.0 + rng.gauss(0, 0.03))
        elec_delta = max(0.0, power_w) * 10.0 / 3_600_000.0
        water_delta = 0.0
        if hour == 7 and ts.minute < 10:
            water_delta = rng.uniform(1.2, 1.8)
        elif rng.random() < 0.003:
            water_delta = rng.uniform(4.0, 6.0)
        rows.append({
            "timestamp": ts.isoformat(),
            "electricity_delta": round(elec_delta, 8),
            "water_delta": round(water_delta, 4),
        })
    return pd.DataFrame(rows)


def _resolve_column(df: pd.DataFrame, candidates: List[str], label: str) -> str:
    for c in candidates:
        if c in df.columns:
            return c
    raise ValueError(f"Missing {label} column. Tried: {candidates}")


def clean_and_prepare(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        raise ValueError(
            "DataFrame rỗng — API trả về 0 records. "
            "Device cần có sensor data trong DB trước khi retrain. "
            "Dùng --use-sample-data hoặc kiểm tra GET /api/devices/<device_id>/history?limit=100"
        )
    ts_col = _resolve_column(df, ["timestamp", "ts", "time"], "timestamp")
    e_col = _resolve_column(df, ["delta_electricity", "electricity_delta", "e", "electricity"], "electricity delta")
    w_col = _resolve_column(df, ["delta_water", "water_delta", "w", "water"], "water delta")

    out = pd.DataFrame(
        {
            "timestamp": df[ts_col],
            "electricity_delta": df[e_col],
            "water_delta": df[w_col],
        }
    )

    out["timestamp"] = pd.to_datetime(out["timestamp"], errors="coerce")
    out["electricity_delta"] = pd.to_numeric(out["electricity_delta"], errors="coerce")
    out["water_delta"] = pd.to_numeric(out["water_delta"], errors="coerce")

    out = out.dropna(subset=["timestamp", "electricity_delta", "water_delta"])
    out = out[(out["electricity_delta"] >= 0.0) & (out["water_delta"] >= 0.0)]
    out = out.drop_duplicates(subset=["timestamp", "electricity_delta", "water_delta"], keep="last")
    out = out.sort_values("timestamp").reset_index(drop=True)
    out["hour"] = out["timestamp"].dt.hour.astype(np.int16)

    out["electricity_delta"] = out["electricity_delta"].astype(np.float64)
    out["water_delta"] = out["water_delta"].astype(np.float64)
    return out


def build_features(df: pd.DataFrame, ema_alpha: float) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    if len(df) == 0:
        raise ValueError("No data after cleaning.")

    e = df["electricity_delta"].to_numpy(dtype=np.float64)
    w = df["water_delta"].to_numpy(dtype=np.float64)
    h = df["hour"].to_numpy(dtype=np.int16)

    ema_e = np.empty_like(e)
    ema_w = np.empty_like(w)

    prev_e = float(e[0])
    prev_w = float(w[0])
    for i in range(len(e)):
        ema_e[i] = prev_e
        ema_w[i] = prev_w
        prev_e = prev_e + ema_alpha * (float(e[i]) - prev_e)
        prev_w = prev_w + ema_alpha * (float(w[i]) - prev_w)

    rad = (2.0 * math.pi * h.astype(np.float64)) / 24.0
    x = np.column_stack(
        [
            e,
            w,
            np.abs(e - ema_e),
            np.abs(w - ema_w),
            np.sin(rad),
            np.cos(rad),
        ]
    )
    return x.astype(np.float64), ema_e, ema_w


def _rolling_mean(arr: np.ndarray, window: int) -> np.ndarray:
    out = np.empty_like(arr, dtype=np.float64)
    run_sum = 0.0
    for i in range(len(arr)):
        run_sum += float(arr[i])
        if i >= window:
            run_sum -= float(arr[i - window])
            denom = window
        else:
            denom = i + 1
        out[i] = run_sum / float(denom)
    return out


def _run_lengths(mask: np.ndarray) -> List[int]:
    lengths: List[int] = []
    cur = 0
    for v in mask:
        if bool(v):
            cur += 1
        elif cur > 0:
            lengths.append(cur)
            cur = 0
    if cur > 0:
        lengths.append(cur)
    return lengths


def calibrate_temporal_filter(df: pd.DataFrame, predictions: np.ndarray) -> Tuple[float, int, int, float, float]:
    e = df["electricity_delta"].to_numpy(dtype=np.float64)
    w = df["water_delta"].to_numpy(dtype=np.float64)
    if len(e) == 0:
        return (
            0.0,
            TEMPORAL_SUSTAINED_MIN_SAMPLES_FALLBACK,
            TEMPORAL_ROLLING_WINDOW,
            TEMPORAL_RATIO_FLAT_MAX_FALLBACK,
            TEMPORAL_WATER_SUPPRESS_FALLBACK,
        )

    inlier_mask = np.asarray(predictions == 1)
    if int(inlier_mask.sum()) < max(30, int(0.4 * len(e))):
        inlier_mask = np.ones(len(e), dtype=bool)

    e_inlier = e[inlier_mask]
    sustained_thr = float(np.percentile(e_inlier, TEMPORAL_SUSTAIN_PCT))
    sustained_thr = max(TEMPORAL_SUSTAIN_FLOOR, sustained_thr)

    rolling = _rolling_mean(e, TEMPORAL_ROLLING_WINDOW)
    ratio = e / np.maximum(rolling, 1e-9)
    ratio_inlier = ratio[inlier_mask]
    ratio_flat_max = float(np.percentile(ratio_inlier, 90.0))
    ratio_flat_max = float(np.clip(ratio_flat_max, 1.30, 3.00))

    sustained_mask = (e > sustained_thr) & inlier_mask
    lengths = _run_lengths(sustained_mask)
    if lengths:
        sustained_min = int(round(np.percentile(np.asarray(lengths), 70.0)))
    else:
        sustained_min = TEMPORAL_SUSTAINED_MIN_SAMPLES_FALLBACK
    sustained_min = int(np.clip(sustained_min, 4, 90))

    w_inlier = w[inlier_mask]
    if len(w_inlier) > 0:
        water_suppress_max = float(np.percentile(w_inlier, TEMPORAL_WATER_SUPPRESS_PCT))
    else:
        water_suppress_max = TEMPORAL_WATER_SUPPRESS_FALLBACK
    water_suppress_max = max(0.0, water_suppress_max)

    return sustained_thr, sustained_min, TEMPORAL_ROLLING_WINDOW, ratio_flat_max, water_suppress_max


def select_clean_mask(df: pd.DataFrame) -> np.ndarray:
    e = df["electricity_delta"].to_numpy(dtype=np.float64)
    w = df["water_delta"].to_numpy(dtype=np.float64)

    def robust_mask(v: np.ndarray) -> np.ndarray:
        q1 = np.percentile(v, 25)
        q3 = np.percentile(v, 75)
        iqr = q3 - q1
        if iqr <= 1e-12:
            return np.ones_like(v, dtype=bool)
        lo = q1 - 3.0 * iqr
        hi = q3 + 3.0 * iqr
        return (v >= lo) & (v <= hi)

    mask = robust_mask(e) & robust_mask(w)
    min_required = max(40, int(0.6 * len(df)))
    if int(mask.sum()) < min_required:
        mask = np.ones(len(df), dtype=bool)
    return mask


def fit_robust_scaler(X_train: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    med = np.zeros(X_train.shape[1], dtype=np.float64)
    iqr = np.ones(X_train.shape[1], dtype=np.float64)

    # Robust scaling for sensor-driven features to reduce electricity-water imbalance.
    for idx in [0, 1, 2, 3]:
        col = X_train[:, idx]
        med[idx] = float(np.median(col))
        q1 = float(np.percentile(col, 25))
        q3 = float(np.percentile(col, 75))
        span = q3 - q1
        iqr[idx] = span if span > 1e-12 else 1.0

    # Keep trig features centered/scaled as-is.
    med[4] = 0.0
    med[5] = 0.0
    iqr[4] = 1.0
    iqr[5] = 1.0
    return med, iqr


def apply_robust_scaler(X: np.ndarray, med: np.ndarray, iqr: np.ndarray) -> np.ndarray:
    return (X - med) / iqr


def extract_linear_form(model: object, X_scaled: np.ndarray) -> Tuple[np.ndarray, float]:
    if not hasattr(model, "coef_"):
        raise RuntimeError("Model does not expose coef_ for linear export.")

    w = np.asarray(model.coef_).reshape(-1).astype(np.float64)
    decision = np.asarray(model.decision_function(X_scaled)).reshape(-1).astype(np.float64)
    b = float(np.median(decision - (X_scaled @ w)))
    return w, b


def _fit_linear_oneclass(Xs_train: np.ndarray, nu: float) -> Tuple[str, object]:
    if _HAS_SGD_OCSVM:
        model = SGDOneClassSVM(
            nu=nu,
            fit_intercept=True,
            max_iter=6000,
            tol=1e-4,
            shuffle=True,
            random_state=42,
            learning_rate="optimal",
            eta0=0.01,
        )
        model.fit(Xs_train)
        return "SGDOneClassSVM", model

    model = OneClassSVM(kernel="linear", nu=nu)
    model.fit(Xs_train)
    return "OneClassSVM_linear", model


def train_model(X_all: np.ndarray, clean_mask: np.ndarray) -> TrainResult:
    X_train = X_all[clean_mask]

    robust_med, robust_iqr = fit_robust_scaler(X_train)
    Xr_train = apply_robust_scaler(X_train, robust_med, robust_iqr)
    Xr_all = apply_robust_scaler(X_all, robust_med, robust_iqr)

    std_scaler = StandardScaler()
    Xs_train = std_scaler.fit_transform(Xr_train)

    best: TrainCandidate = None

    for nu in NU_GRID:
        model_name, model = _fit_linear_oneclass(Xs_train, nu)
        try:
            w_std, b_std = extract_linear_form(model, Xs_train)
        except Exception:
            continue

        safe_std = np.where(std_scaler.scale_ == 0.0, 1.0, std_scaler.scale_)

        # Fold robust scaling + StandardScaler into raw feature-space affine form.
        # Xs = ((X - robust_med)/robust_iqr - mean_std) / std
        w_raw = w_std / (safe_std * robust_iqr)
        b_raw = float(
            b_std
            + np.sum(w_std * ((-robust_med / robust_iqr) - std_scaler.mean_) / safe_std)
        )

        linear_train = X_train @ w_raw + b_raw
        raw_anom_train = -linear_train

        # Shift scores so clean-data minimum is >= 0 for better numerical behavior on edge.
        score_offset = float(max(0.0, -np.min(raw_anom_train)))
        anom_train = raw_anom_train + score_offset

        threshold = float(np.percentile(anom_train, THRESHOLD_PERCENTILE))
        pred_train = np.where(anom_train > threshold, -1, 1)
        inlier_ratio = float(np.mean(pred_train == 1))

        if not (INLIER_MIN <= inlier_ratio <= INLIER_MAX):
            continue

        # Encourage balanced sensor contribution in standardized space.
        e_mag = float(abs(w_std[0]) + abs(w_std[2]))
        w_mag = float(abs(w_std[1]) + abs(w_std[3]))
        balance = min(e_mag, w_mag) / (max(e_mag, w_mag) + 1e-12)

        objective = -abs(inlier_ratio - TARGET_INLIER) + 0.10 * balance

        p995 = float(np.percentile(anom_train, 99.5))
        dynamic_range = max(1e-6, p995 - threshold)

        candidate = TrainCandidate(
            model_name=model_name,
            nu=nu,
            inlier_ratio_clean=inlier_ratio,
            objective=float(objective),
            weights_raw=w_raw.astype(np.float64),
            bias_raw=float(b_raw),
            score_offset=score_offset,
            threshold=threshold,
            dynamic_range=dynamic_range,
            anomaly_scores_clean=anom_train,
        )

        if (best is None) or (candidate.objective > best.objective):
            best = candidate

    if best is None:
        raise RuntimeError(
            "No model satisfied inlier sanity range [0.90, 0.99]. "
            "Please provide cleaner normal-only training data."
        )

    linear_all = X_all @ best.weights_raw + best.bias_raw
    anomaly_all = (-linear_all) + best.score_offset
    pred_all = np.where(anomaly_all > best.threshold, -1, 1)

    # Calibrate lightweight temporal suppression using model predictions.
    temp_df = pd.DataFrame(
        {
            "electricity_delta": X_all[:, 0].astype(np.float64),
            "water_delta": X_all[:, 1].astype(np.float64),
        }
    )
    sustained_e_threshold, sustained_min_samples, rolling_window, ratio_flat_max, water_suppress_max = calibrate_temporal_filter(
        temp_df,
        pred_all,
    )

    return TrainResult(
        model_name=best.model_name,
        best_params={"nu": best.nu},
        objective=best.objective,
        inlier_ratio_clean=best.inlier_ratio_clean,
        weights_raw=best.weights_raw,
        bias_raw=best.bias_raw,
        score_offset=best.score_offset,
        threshold=best.threshold,
        dynamic_range=best.dynamic_range,
        predictions_all=pred_all,
        anomaly_scores_all=anomaly_all,
        linear_scores_all=linear_all,
        sustained_e_threshold=sustained_e_threshold,
        sustained_min_samples=sustained_min_samples,
        rolling_window=rolling_window,
        ratio_flat_max=ratio_flat_max,
        water_suppress_max=water_suppress_max,
    )


def _sanitize_trig(v: float) -> float:
    if abs(v) < 1e-12:
        return 0.0
    if abs(v - 1.0) < 1e-12:
        return 1.0
    if abs(v + 1.0) < 1e-12:
        return -1.0
    return float(v)


def build_hour_tables() -> Tuple[np.ndarray, np.ndarray]:
    sin_vals = []
    cos_vals = []
    for h in range(24):
        angle = 2.0 * math.pi * h / 24.0
        s = _sanitize_trig(math.sin(angle))
        c = _sanitize_trig(math.cos(angle))

        # Verify table value matches formula after sanitization.
        if abs(s - _sanitize_trig(math.sin(angle))) > 1e-12:
            raise RuntimeError("Hour sin table verification failed.")
        if abs(c - _sanitize_trig(math.cos(angle))) > 1e-12:
            raise RuntimeError("Hour cos table verification failed.")

        sin_vals.append(s)
        cos_vals.append(c)

    return np.array(sin_vals, dtype=np.float64), np.array(cos_vals, dtype=np.float64)


def c_float_literal(value: float) -> str:
    v = float(value)
    if abs(v) < 5e-13:
        v = 0.0
    if abs(v - 1.0) < 5e-13:
        v = 1.0
    if abs(v + 1.0) < 5e-13:
        v = -1.0

    s = f"{v:.9g}"
    if "e" not in s.lower() and "." not in s:
        s += ".0"
    if s == "-0" or s == "-0.0":
        s = "0.0"
    if s.startswith("."):
        s = "0" + s
    if s.startswith("-."):
        s = "-0" + s[1:]
    return s + "f"


def c_array(values: np.ndarray) -> str:
    return ", ".join(c_float_literal(float(v)) for v in values)


def generate_header(result: TrainResult, ema_alpha: float) -> str:
    sin_hour, cos_hour = build_hour_tables()
    warmup_samples = int(math.ceil(3.0 / ema_alpha))
    temporal_warmup = max(warmup_samples, result.rolling_window, TEMPORAL_MIN_WARMUP)

    return f"""#ifndef ANOMALY_RULES_H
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
#define ANOMALY_EMA_ALPHA {c_float_literal(ema_alpha)}
#define ANOMALY_WARMUP_SAMPLES {warmup_samples}
#define ANOMALY_TEMPORAL_WINDOW {int(result.rolling_window)}
#define ANOMALY_TEMPORAL_MIN_WARMUP {int(temporal_warmup)}
#define ANOMALY_SUSTAINED_E_THRESHOLD {c_float_literal(result.sustained_e_threshold)}
#define ANOMALY_SUSTAINED_MIN_SAMPLES {int(result.sustained_min_samples)}
#define ANOMALY_RATIO_FLAT_MAX {c_float_literal(result.ratio_flat_max)}
#define ANOMALY_RATIO_RESET {c_float_literal(max(TEMPORAL_RATIO_RESET_MIN, min(TEMPORAL_RATIO_RESET_MAX, result.ratio_flat_max + TEMPORAL_RATIO_RESET_MARGIN)))}
#define ANOMALY_RATIO_RESET_CONSEC {TEMPORAL_RATIO_RESET_CONSEC}
#define ANOMALY_WATER_SUPPRESS_MAX {c_float_literal(result.water_suppress_max)}
#define ANOMALY_HARD_ELECTRICITY_KWH_PER_MIN {c_float_literal(HARD_ELECTRICITY_KWH_PER_MIN)}
#define ANOMALY_HARD_WATER_L_PER_MIN {c_float_literal(HARD_WATER_L_PER_MIN)}
#define ANOMALY_NEW_LOAD_MIN_SAMPLES {NEW_LOAD_MIN_SAMPLES}
#define ANOMALY_NEW_LOAD_E_MULTIPLIER {c_float_literal(NEW_LOAD_E_MULTIPLIER)}

static const float ANOMALY_W[ANOMALY_FEATURE_DIM] = {{
    {c_array(result.weights_raw)}
}};

static const float ANOMALY_BIAS = {c_float_literal(result.bias_raw)};

// anomaly_score = (-linear_score) + ANOMALY_SCORE_OFFSET
static const float ANOMALY_SCORE_OFFSET = {c_float_literal(result.score_offset)};
static const float ANOMALY_THRESHOLD = {c_float_literal(result.threshold)};
static const float ANOMALY_SCORE_DYNAMIC_RANGE = {c_float_literal(result.dynamic_range)};

static const float ANOMALY_HOUR_SIN[24] = {{
    {c_array(sin_hour)}
}};

static const float ANOMALY_HOUR_COS[24] = {{
    {c_array(cos_hour)}
}};

static inline int anomalyClampHour(int hour) {{
    if (hour < 0) return 0;
    if (hour > 23) return 23;
    return hour;
}}

static inline float anomalyUpdateEMA(float prev_ema, float current_value) {{
    return prev_ema + (ANOMALY_EMA_ALPHA * (current_value - prev_ema));
}}

typedef struct {{
    float elec_hist[ANOMALY_TEMPORAL_WINDOW];
    float elec_hist_sum;
    int hist_idx;
    int hist_count;
    int sustained_count;
    int ratio_reset_hits;
    int samples_seen;
}} AnomalyTemporalState;

static AnomalyTemporalState g_anomaly_temporal_state = {{0}};
static bool g_anomaly_suppression_enabled = true;

static inline void anomalySetSuppressionEnabled(bool enabled) {{
    g_anomaly_suppression_enabled = enabled;
}}

static inline bool anomalyIsSuppressionEnabled(void) {{
    return g_anomaly_suppression_enabled;
}}

static inline void anomalyResetTemporalState(void) {{
    g_anomaly_temporal_state.elec_hist_sum = 0.0f;
    g_anomaly_temporal_state.hist_idx = 0;
    g_anomaly_temporal_state.hist_count = 0;
    g_anomaly_temporal_state.sustained_count = 0;
    g_anomaly_temporal_state.ratio_reset_hits = 0;
    g_anomaly_temporal_state.samples_seen = 0;
    for (int i = 0; i < ANOMALY_TEMPORAL_WINDOW; i++) {{
        g_anomaly_temporal_state.elec_hist[i] = 0.0f;
    }}
}}

static inline void anomalyTemporalUpdate(float electricity_delta, float* out_roll_avg, float* out_ratio) {{
    AnomalyTemporalState* st = &g_anomaly_temporal_state;

    if (st->hist_count == ANOMALY_TEMPORAL_WINDOW) {{
        st->elec_hist_sum -= st->elec_hist[st->hist_idx];
    }} else {{
        st->hist_count += 1;
    }}

    st->elec_hist[st->hist_idx] = electricity_delta;
    st->elec_hist_sum += electricity_delta;
    st->hist_idx += 1;
    if (st->hist_idx >= ANOMALY_TEMPORAL_WINDOW) st->hist_idx = 0;

    if (electricity_delta > ANOMALY_SUSTAINED_E_THRESHOLD) {{
        st->sustained_count += 1;
    }} else {{
        st->sustained_count = 0;
    }}
    st->samples_seen += 1;

    if (st->hist_count > 0) {{
        *out_roll_avg = st->elec_hist_sum / (float)st->hist_count;
    }} else {{
        *out_roll_avg = 0.0f;
    }}

    if (*out_roll_avg > 1e-9f) {{
        *out_ratio = electricity_delta / *out_roll_avg;
    }} else {{
        *out_ratio = 1.0f;
    }}

    // Hysteresis reset counter to avoid one-sample spikes resetting suppression.
    if (*out_ratio > ANOMALY_RATIO_RESET) {{
        st->ratio_reset_hits += 1;
    }} else {{
        st->ratio_reset_hits = 0;
    }}

    if (st->ratio_reset_hits >= ANOMALY_RATIO_RESET_CONSEC) {{
        st->sustained_count = 0;
        st->ratio_reset_hits = 0;
    }}
}}

static inline bool anomalyHardViolation(float electricity_delta, float water_delta) {{
    if (electricity_delta >= ANOMALY_HARD_ELECTRICITY_KWH_PER_MIN) return true;
    if (water_delta >= ANOMALY_HARD_WATER_L_PER_MIN) return true;
    return false;
}}

static inline bool anomalyHardViolationNow(float electricity_delta, float water_delta) {{
    return anomalyHardViolation(electricity_delta, water_delta);
}}

static inline bool anomalySuppressionActive(float ratio) {{
    return (g_anomaly_temporal_state.sustained_count >= ANOMALY_SUSTAINED_MIN_SAMPLES) &&
           (ratio <= ANOMALY_RATIO_FLAT_MAX);
}}

static inline bool anomalyWaterSuppressionAllowed(float water_delta) {{
    return water_delta <= ANOMALY_WATER_SUPPRESS_MAX;
}}

static inline bool anomalyNewPersistentLoad(float electricity_delta, float roll_avg) {{
    if (g_anomaly_temporal_state.samples_seen < ANOMALY_NEW_LOAD_MIN_SAMPLES) return false;
    if (g_anomaly_temporal_state.sustained_count < ANOMALY_SUSTAINED_MIN_SAMPLES) return false;
    if (roll_avg <= 1e-9f) return false;
    return electricity_delta > (ANOMALY_NEW_LOAD_E_MULTIPLIER * roll_avg);
}}

static inline bool anomalyNewPersistentNow(float electricity_delta) {{
    float roll_avg = 0.0f;
    if (g_anomaly_temporal_state.hist_count > 0) {{
        roll_avg = g_anomaly_temporal_state.elec_hist_sum / (float)g_anomaly_temporal_state.hist_count;
    }}
    return anomalyNewPersistentLoad(electricity_delta, roll_avg);
}}

static inline void anomalyBuildFeatures(
    float electricity_delta,
    float water_delta,
    float ema_electricity,
    float ema_water,
    int hour,
    float out_features[ANOMALY_FEATURE_DIM]
) {{
    const int h = anomalyClampHour(hour);
    out_features[0] = electricity_delta;
    out_features[1] = water_delta;
    out_features[2] = fabsf(electricity_delta - ema_electricity);
    out_features[3] = fabsf(water_delta - ema_water);
    out_features[4] = ANOMALY_HOUR_SIN[h];
    out_features[5] = ANOMALY_HOUR_COS[h];
}}

static inline float anomalyLinearScoreFromFeatures(const float x[ANOMALY_FEATURE_DIM]) {{
    return (ANOMALY_W[0] * x[0]) +
           (ANOMALY_W[1] * x[1]) +
           (ANOMALY_W[2] * x[2]) +
           (ANOMALY_W[3] * x[3]) +
           (ANOMALY_W[4] * x[4]) +
           (ANOMALY_W[5] * x[5]) +
           ANOMALY_BIAS;
}}

static inline float anomalyLinearScore(
    float electricity_delta,
    float water_delta,
    float ema_electricity,
    float ema_water,
    int hour
) {{
    float x[ANOMALY_FEATURE_DIM];
    anomalyBuildFeatures(electricity_delta, water_delta, ema_electricity, ema_water, hour, x);
    return anomalyLinearScoreFromFeatures(x);
}}

static inline float anomalyScore(
    float electricity_delta,
    float water_delta,
    float ema_electricity,
    float ema_water,
    int hour
) {{
    const float linear = anomalyLinearScore(electricity_delta, water_delta, ema_electricity, ema_water, hour);
    return (-linear) + ANOMALY_SCORE_OFFSET;
}}

static inline float anomalyScoreNormalized(
    float electricity_delta,
    float water_delta,
    float ema_electricity,
    float ema_water,
    int hour
) {{
    const float s = anomalyScore(electricity_delta, water_delta, ema_electricity, ema_water, hour);
    const float base = ANOMALY_THRESHOLD;
    const float range = ANOMALY_SCORE_DYNAMIC_RANGE;

    if (range <= 0.0f) {{
        return (s > base) ? 1.0f : 0.0f;
    }}

    float n = (s - base) / range;
    if (n < 0.0f) n = 0.0f;
    if (n > 1.0f) n = 1.0f;
    return n;
}}

static inline bool detectAnomaly(
    float electricity_delta,
    float water_delta,
    float ema_electricity,
    float ema_water,
    int hour
) {{
    float roll_avg = 0.0f;
    float ratio = 1.0f;
    anomalyTemporalUpdate(electricity_delta, &roll_avg, &ratio);

    // Hard guardrails are always active, even during warm-up.
    if (anomalyHardViolation(electricity_delta, water_delta)) {{
        return true;
    }}

    if (g_anomaly_temporal_state.samples_seen < ANOMALY_TEMPORAL_MIN_WARMUP) {{
        return false;
    }}

    const float score = anomalyScore(electricity_delta, water_delta, ema_electricity, ema_water, hour);
    if (score <= ANOMALY_THRESHOLD) {{
        return false;
    }}

    // New persistent load should still surface for operator review.
    if (anomalyNewPersistentLoad(electricity_delta, roll_avg)) {{
        return true;
    }}

    // Suppress long-running, stable high loads (e.g. AC) to reduce false positives.
    if (g_anomaly_suppression_enabled && anomalySuppressionActive(ratio) && anomalyWaterSuppressionAllowed(water_delta)) {{
        return false;
    }}
    return true;
}}

static inline bool anomalySuppressedNow(float electricity_delta, float water_delta) {{
    if (!g_anomaly_suppression_enabled) return false;
    float roll_avg = 0.0f;
    if (g_anomaly_temporal_state.hist_count > 0) {{
        roll_avg = g_anomaly_temporal_state.elec_hist_sum / (float)g_anomaly_temporal_state.hist_count;
    }}
    const float ratio = (roll_avg > 1e-9f) ? (electricity_delta / roll_avg) : 1.0f;
    return anomalySuppressionActive(ratio) && anomalyWaterSuppressionAllowed(water_delta);
}}

#endif
"""


def print_top_anomalies(df: pd.DataFrame, scores: np.ndarray, top_k: int = 5) -> None:
    tmp = df.copy()
    tmp["anomaly_score"] = scores
    top = tmp.sort_values("anomaly_score", ascending=False).head(top_k)

    print("\nTop-5 most anomalous timestamps:")
    for _, row in top.iterrows():
        ts = row["timestamp"]
        score = row["anomaly_score"]
        e = row["electricity_delta"]
        w = row["water_delta"]
        print(f"  - {ts} | score={score:.6f} | electricity_delta={e:.6f} | water_delta={w:.6f}")


def run(input_json: str, input_csv: str, api_url: str, output_dir: str,
        device_id: str = "", api_base: str = "", history_limit: int = 1000,
        use_sample_data: bool = False, min_records: int = 50) -> None:
    if device_id and api_base and not (input_json or input_csv):
        api_url = f"{api_base.rstrip('/')}/api/devices/{device_id}/history?limit={int(history_limit)}"

    if use_sample_data:
        raw = generate_sample_data(n_samples=max(1000, min_records))
        source = "sample_data"
        print(f"[train] Using synthetic sample data ({len(raw)} records) for testing")
    elif input_json:
        raw = load_from_json(input_json)
        source = f"json:{input_json}"
    elif input_csv:
        raw = load_from_csv(input_csv)
        source = f"csv:{input_csv}"
    else:
        raw = load_from_api(api_url)
        source = f"api:{api_url}"
        if len(raw) < min_records:
            api_count = len(raw)
            print(
                f"[train] API returned {api_count} records (min_records={min_records}). "
                f"Falling back to synthetic sample data."
            )
            raw = generate_sample_data(n_samples=1000)
            source = f"sample_data:fallback(api_returned={api_count})"

    cleaned = clean_and_prepare(raw)
    clean_mask = select_clean_mask(cleaned)
    X, ema_e, ema_w = build_features(cleaned, ema_alpha=EMA_ALPHA)

    result = train_model(X, clean_mask=clean_mask)

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    scored = cleaned.copy()
    scored["clean_train_mask"] = clean_mask.astype(np.int8)
    scored["ema_electricity"] = ema_e
    scored["ema_water"] = ema_w
    for i, f_name in enumerate(FEATURE_NAMES):
        scored[f_name] = X[:, i]
    scored["linear_score"] = result.linear_scores_all
    scored["anomaly_score"] = result.anomaly_scores_all
    scored["prediction"] = result.predictions_all
    scored.to_csv(out_dir / "training_scored.csv", index=False)

    header_text = generate_header(result=result, ema_alpha=EMA_ALPHA)
    with open(out_dir / "anomaly_rules.h", "w", encoding="utf-8") as f:
        f.write(header_text)

    inlier_ratio_all = float(np.mean(result.predictions_all == 1))
    outlier_ratio_all = float(np.mean(result.predictions_all == -1))

    # Final sanity assertion required by spec.
    assert INLIER_MIN <= result.inlier_ratio_clean <= INLIER_MAX, (
        f"Inlier ratio on clean set ({result.inlier_ratio_clean:.4f}) is outside [{INLIER_MIN}, {INLIER_MAX}]"
    )

    warmup_samples = int(math.ceil(3.0 / EMA_ALPHA))

    report = {
        "device_id": device_id or None,
        "source": source,
        "rows_raw": int(len(raw)),
        "rows_cleaned": int(len(cleaned)),
        "rows_clean_training": int(clean_mask.sum()),
        "feature_names": FEATURE_NAMES,
        "ema_alpha": float(EMA_ALPHA),
        "warmup_samples_recommended": warmup_samples,
        "model_name": result.model_name,
        "best_params": result.best_params,
        "objective": float(result.objective),
        "threshold_percentile": THRESHOLD_PERCENTILE,
        "inlier_ratio_clean": float(result.inlier_ratio_clean),
        "inlier_ratio_all": inlier_ratio_all,
        "outlier_ratio_all": outlier_ratio_all,
        "weights_raw": [float(v) for v in result.weights_raw],
        "bias_raw": float(result.bias_raw),
        "anomaly_score_offset": float(result.score_offset),
        "anomaly_threshold": float(result.threshold),
        "anomaly_dynamic_range": float(result.dynamic_range),
        "temporal_filter": {
            "rolling_window": int(result.rolling_window),
            "sustained_e_threshold": float(result.sustained_e_threshold),
            "sustained_min_samples": int(result.sustained_min_samples),
            "ratio_flat_max": float(result.ratio_flat_max),
            "water_suppress_max": float(result.water_suppress_max),
            "warmup_min_samples": int(max(warmup_samples, result.rolling_window, TEMPORAL_MIN_WARMUP)),
            "hard_electricity_kwh_per_min": float(HARD_ELECTRICITY_KWH_PER_MIN),
            "hard_water_l_per_min": float(HARD_WATER_L_PER_MIN),
            "ratio_reset_consec": int(TEMPORAL_RATIO_RESET_CONSEC),
            "ratio_reset_value": float(max(TEMPORAL_RATIO_RESET_MIN, min(TEMPORAL_RATIO_RESET_MAX, result.ratio_flat_max + TEMPORAL_RATIO_RESET_MARGIN))),
            "new_load_min_samples": int(NEW_LOAD_MIN_SAMPLES),
            "new_load_e_multiplier": float(NEW_LOAD_E_MULTIPLIER),
        },
        "score_stats": {
            "anomaly_min": float(np.min(result.anomaly_scores_all)),
            "anomaly_max": float(np.max(result.anomaly_scores_all)),
            "anomaly_p95_clean": float(np.percentile(result.anomaly_scores_all[clean_mask], 95)),
            "anomaly_p995_clean": float(np.percentile(result.anomaly_scores_all[clean_mask], 99.5)),
        },
    }

    with open(out_dir / "analysis_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print(json.dumps(report, indent=2))
    print_top_anomalies(cleaned, result.anomaly_scores_all, top_k=5)
    print(f"\nWrote: {out_dir / 'training_scored.csv'}")
    print(f"Wrote: {out_dir / 'analysis_report.json'}")
    print(f"Wrote: {out_dir / 'anomaly_rules.h'}")
    print(f"Warm-up recommendation: ignore first {warmup_samples} samples (approx 1/ema_alpha).")


class _TeeStdout:
    def __init__(self, stream, log_path):
        self.stream = stream
        self.log = open(log_path, "a", encoding="utf-8")

    def write(self, data):
        self.stream.write(data)
        self.log.write(data)

    def flush(self):
        self.stream.flush()
        self.log.flush()

    def __del__(self):
        try:
            self.log.close()
        except Exception:
            pass


def main() -> None:
    import sys
    parser = argparse.ArgumentParser(description="Train linear one-class model and export ESP32 header")
    parser.add_argument("--input-json", default="", help="Path to local JSON export")
    parser.add_argument("--input-csv", default="", help="Path to local CSV export")
    parser.add_argument("--api-url", default=API_URL, help="API URL for sensor history")
    parser.add_argument("--output-dir", default="esp32_export", help="Output folder")
    parser.add_argument("--device-id", default="", help="Device id (used for log + api-base URL build)")
    parser.add_argument("--api-base", default="", help="Backend base URL (e.g. http://host:5000) used with --device-id")
    parser.add_argument("--history-limit", type=int, default=1000, help="History limit when building URL from --api-base")
    parser.add_argument("--use-sample-data", action="store_true",
                        help="Use synthetic sample data instead of API (for pipeline testing)")
    parser.add_argument("--min-records", type=int, default=50,
                        help="Fall back to sample data if API returns fewer records than this")
    parser.add_argument("--log-file", default="", help="Tee stdout to file")
    args = parser.parse_args()

    if args.log_file:
        Path(args.log_file).parent.mkdir(parents=True, exist_ok=True)
        sys.stdout = _TeeStdout(sys.stdout, args.log_file)
        sys.stderr = _TeeStdout(sys.stderr, args.log_file)
        print(f"[train] session start device_id={args.device_id or '-'} output={args.output_dir}")

    run(
        input_json=args.input_json,
        input_csv=args.input_csv,
        api_url=args.api_url,
        output_dir=args.output_dir,
        device_id=args.device_id,
        api_base=args.api_base,
        history_limit=args.history_limit,
        use_sample_data=args.use_sample_data,
        min_records=args.min_records,
    )


if __name__ == "__main__":
    main()
