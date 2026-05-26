export interface IotDevice {
  device_id: string;
  status: string;
  is_online: boolean;
  last_update: string | null;
  room_id: number | null;
  room_number: string | null;
  landlord_account_id: number | null;
  landlord_username: string | null;
  landlord_full_name: string | null;
  label: string | null;
  service_enabled: boolean;
}

export interface IotDeviceDetail {
  device_id: string;
  sensor: Record<string, unknown> | null;
  connection: Record<string, unknown> | null;
  cumulative: Record<string, unknown> | null;
  history: unknown[] | null;
  alerts: unknown[] | null;
  room_id: number | null;
  room_number: string | null;
  landlord_account_id: number | null;
  landlord_username: string | null;
  landlord_full_name: string | null;
  label: string | null;
  service_enabled: boolean;
}

export interface IotCumulative {
  device_id: string;
  cumulative_electricity: number;
  cumulative_water: number;
  last_electricity: number;
  last_water: number;
  is_online: boolean;
  last_update: string | null;
  room_id: number | null;
  room_number: string | null;
}

export interface IotHistoryRecord {
  timestamp: string;
  device_id: string;
  electricity_delta: number;
  water_delta: number;
  electricity_total: number | null;
  water_total: number | null;
}

export interface IotAssignRequest {
  device_id: string;
  room_id: number;
  label?: string;
}

export interface IotAutoFillRequest {
  month: number;
  year: number;
  device_id?: string;
}

export interface IotAutoFillResult {
  room_id: number;
  room_number: string;
  device_id: string;
  electric_start: number;
  electric_end: number;
  water_start: number;
  water_end: number;
  status: "created" | "updated" | "skipped";
}

export interface IotAggregation {
  bucket: string;
  device_id: string;
  total_electricity: number;
  total_water: number;
  readings: number;
}

export interface IotMapping {
  id: number;
  device_id: string;
  room_id: number;
  room_number: string | null;
  label: string | null;
  is_active: boolean;
  service_enabled: boolean;
}

export interface OtaRelease {
  version?: string;
  filename?: string;
  build_time?: string;
  size_bytes?: number;
  signed_token?: string;
  [k: string]: unknown;
}

export interface OtaDeployment {
  deployment_id?: string;
  device_id?: string;
  state?: string;
  version?: string;
  started_at?: string;
  finished_at?: string;
  fail_reason?: string;
  error?: string;
  [k: string]: unknown;
}

export interface OtaDeviceDeployments {
  device: Record<string, unknown> | null;
  latest_version: string | null;
  latest_deployment: OtaDeployment | null;
  releases: OtaRelease[];
}

export interface IotAssignmentStatus {
  enabled: boolean;
  reason: "no_landlord" | "landlord_disabled" | null;
}
