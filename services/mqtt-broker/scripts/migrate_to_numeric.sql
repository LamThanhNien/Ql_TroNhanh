-- PostgreSQL Migration Script: FLOAT to Exact NUMERIC
-- This script safely casts existing approximate floating point data into exact numeric types.

BEGIN;

-- 1. Migrate Sensor Readings Data
ALTER TABLE sensor_data 
  ALTER COLUMN electricity_delta TYPE NUMERIC(18, 10) USING electricity_delta::NUMERIC,
  ALTER COLUMN water_delta TYPE NUMERIC(18, 6) USING water_delta::NUMERIC;

-- 2. Migrate Device Cumulative Data
ALTER TABLE device_cumulative 
  ALTER COLUMN cumulative_electricity TYPE NUMERIC(18, 10) USING cumulative_electricity::NUMERIC,
  ALTER COLUMN cumulative_water TYPE NUMERIC(18, 6) USING cumulative_water::NUMERIC,
  ALTER COLUMN last_electricity TYPE NUMERIC(18, 10) USING last_electricity::NUMERIC,
  ALTER COLUMN last_water TYPE NUMERIC(18, 6) USING last_water::NUMERIC;

-- Optional Validation
-- SELECT column_name, data_type, numeric_precision, numeric_scale 
-- FROM information_schema.columns 
-- WHERE table_name IN ('sensor_data', 'device_cumulative');

COMMIT;
