export interface RoomImageResponse {
  image_id: number;
  file_name: string;
  file_path: string;
  image_url: string;
  is_primary: boolean;
  created_date?: string;
}

export interface RoomResponse {
  room_id: number;
  room_number: string;
  price: number;
  area?: number;
  description?: string;
  status: number;
  created_date?: string;
  images?: RoomImageResponse[];
  primary_image_url?: string;
  current_tenant_name?: string;
  current_contract_id?: number;
  has_unpaid_rent?: boolean;
  unpaid_rent_amount?: number;
}

export interface RoomCreate {
  room_number: string;
  price: number;
  area?: number;
  description?: string;
}

export interface RoomUpdate {
  room_number?: string;
  price?: number;
  area?: number;
  description?: string;
}
