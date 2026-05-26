-- Add cumulative total columns for ESP32 TOTAL values (idempotent)
-- Run against PostgreSQL when upgrading schema

BEGIN;

ALTER TABLE sensor_data
  ADD COLUMN IF NOT EXISTS electricity_total NUMERIC(18, 10),
  ADD COLUMN IF NOT EXISTS water_total NUMERIC(18, 6);

-- Optional: backfill totals if you have existing cumulative data elsewhere.
-- For now, leave NULL and let new incoming data populate these.

COMMIT;
