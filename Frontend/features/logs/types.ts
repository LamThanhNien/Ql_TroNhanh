export interface ActivityLogResponse {
  log_id: number;
  account_id?: number;
  username?: string;
  action: string;
  target_type?: string;
  target_id?: number;
  description?: string;
  ip_address?: string;
  created_date?: string;
}
