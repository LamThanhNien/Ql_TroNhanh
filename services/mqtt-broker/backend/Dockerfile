FROM python:3.12-slim

# System deps for PlatformIO build toolchain
# Added build-essential, gcc, g++ for native compilation
RUN apt-get update && apt-get install -y --no-install-recommends \
    git curl ca-certificates \
    build-essential gcc g++ \
    python3-dev && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Python deps + PlatformIO
COPY services/mqtt-broker/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt platformio

# Backend application
COPY services/mqtt-broker/backend /app/backend

# Alembic config + migrations (must be at /app so script_location = migrations resolves correctly)
COPY services/mqtt-broker/alembic.ini /app/alembic.ini
COPY services/mqtt-broker/migrations /app/migrations

# ESP32 project (needed for `pio run`)
COPY services/mqtt-broker/Code_esp32 /app/Code_esp32

# SVM training script (needed for anomaly model training)
COPY services/SVM /app/SVM

# Pre-install ESP32 platform + libraries from platformio.ini, then do a
# warm-up build so the xtensa toolchain is cached in the image layer.
# Subsequent `pio run` calls at runtime skip the toolchain download entirely.
RUN set -e && \
    echo "Installing ESP32 platform..." && \
    pio platform install espressif32 && \
    echo "Installing project dependencies..." && \
    cd /app/Code_esp32/Esp32demo && \
    pio pkg install && \
    echo "Building firmware..." && \
    pio run

# Persistent volume for firmware binaries & deployment state
VOLUME ["/app/backend/uploads/firmware"]

RUN sed -i 's/\r$//' /app/backend/entrypoint.sh && chmod +x /app/backend/entrypoint.sh

WORKDIR /app/backend
CMD ["/app/backend/entrypoint.sh"]
