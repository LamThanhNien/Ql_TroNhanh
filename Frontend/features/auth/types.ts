export interface LoginRequest {
  username: string;
  password: string;
}

export interface CurrentUser {
  account_id: number;
  username: string;
  full_name: string;
  role: number;
  status: number;
  must_change_password?: number;
  email?: string;
  phone?: string;
}
