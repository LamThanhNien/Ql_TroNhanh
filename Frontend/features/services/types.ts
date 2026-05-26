export interface ServiceResponse {
  service_id: number;
  service_name: string;
  unit_price: number;
  unit?: string;
  description?: string;
  created_date?: string;
}

export interface ServiceCreate {
  service_name: string;
  unit_price: number;
  unit?: string;
  description?: string;
}

export interface ServiceUpdate {
  service_name?: string;
  unit_price?: number;
  unit?: string;
  description?: string;
}
