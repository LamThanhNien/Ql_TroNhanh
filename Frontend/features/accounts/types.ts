export interface AccountResponse {
  account_id: number;
  username: string;
  full_name: string;
  phone?: string;
  email?: string;
  cccd?: string;
  date_of_birth?: string;
  gender?: string;
  place_of_origin?: string;
  permanent_address?: string;
  role: number;
  status: number;
  must_change_password?: number;
  iot_enabled: number;
  created_date?: string;
}

export interface AccountCreate {
  username: string;
  password: string;
  full_name: string;
  phone?: string;
  email?: string;
  cccd?: string;
  date_of_birth?: string;
  gender?: string;
  place_of_origin?: string;
  permanent_address?: string;
  role?: number;
  status?: number;
}

export interface AccountUpdate {
  full_name?: string;
  phone?: string;
  email?: string;
  cccd?: string;
  date_of_birth?: string;
  gender?: string;
  place_of_origin?: string;
  permanent_address?: string;
  role?: number;
  status?: number;
}
