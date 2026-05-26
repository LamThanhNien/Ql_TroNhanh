export interface SoDienNuocResponse {
  id: number;
  room_id: number;
  month: number;
  year: number;
  electric_start: number;
  electric_end: number;
  water_start: number;
  water_end: number;
  electric_usage?: number;
  water_usage?: number;
  source?: "MANUAL" | "IOT";
  confirmation_status?: "CONFIRMED" | "PENDING_CONFIRM";
  confirmed_at?: string | null;
  created_date?: string;
}

export interface SoDienNuocCreate {
  room_id: number;
  month: number;
  year: number;
  electric_start?: number;
  electric_end?: number;
  water_start?: number;
  water_end?: number;
}

export interface SoDienNuocUpdate {
  electric_start?: number;
  water_start?: number;
  electric_end?: number;
  water_end?: number;
}

export interface BulkRecord {
  room_id: number;
  electric_start?: number;
  electric_end: number;
  water_start?: number;
  water_end: number;
}

export interface SoDienNuocBulk {
  month: number;
  year: number;
  records: BulkRecord[];
}
