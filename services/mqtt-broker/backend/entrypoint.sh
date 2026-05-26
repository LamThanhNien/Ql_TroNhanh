#!/bin/sh
set -e

cd /app

echo "[MIGRATE] Running Alembic migrations..."
python -m alembic upgrade head
echo "[MIGRATE] Migrations done."

exec python -u backend/run.py
