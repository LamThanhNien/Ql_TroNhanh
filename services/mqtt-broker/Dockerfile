FROM python:3.12-slim

# System deps for PlatformIO build toolchain
RUN apt-get update && apt-get install -y --no-install-recommends \
    git curl ca-certificates \
    build-essential gcc g++ \
    python3-dev && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Python deps + PlatformIO
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt platformio

# Backend application
COPY backend /app/backend

# Alembic config + migrations
COPY alembic.ini /app/alembic.ini
COPY migrations /app/migrations

# ESP32 project (needed for `pio run`)
COPY Code_esp32 /app/Code_esp32

# Pre-install ESP32 platform + libraries, then warm-up build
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

# Fix Windows line endings + make entrypoint executable
RUN sed -i 's/\r$//' /app/backend/entrypoint.sh && chmod +x /app/backend/entrypoint.sh

WORKDIR /app/backend
CMD ["/app/backend/entrypoint.sh"]
