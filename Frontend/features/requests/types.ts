export interface RequestResponse {
  request_id: number;
  customer_id: number;
  customer_name?: string | null;
  room_id: number;
  room_number?: string | null;
  content: string;
  status: number;
  response?: string;
  created_date?: string;
}

export interface RequestCreate {
  room_id: number;
  content: string;
}

export interface RequestStatusUpdate {
  status: number;
  response?: string;
}
