#!/usr/bin/env bash
# Pre-promote smoke test. Assumes `docker compose --env-file .env.dev up -d` is running.
set -euo pipefail

BASE="${SMOKE_BASE:-http://localhost:8001}"
FRONT="${SMOKE_FRONT:-http://localhost:3000}"
MQTT_HTTP="${SMOKE_MQTT_HTTP:-http://localhost:5000}"

echo "[smoke] backend /health"
curl -fsS "$BASE/health" > /dev/null

echo "[smoke] broker /health"
curl -fsS "$MQTT_HTTP/health" > /dev/null

echo "[smoke] frontend /"
curl -fsS -o /dev/null "$FRONT/"

echo "[smoke] OK"
