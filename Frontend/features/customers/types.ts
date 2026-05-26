export interface AutoContractData {
  room_id: number;
  start_date: string;
  end_date: string;
  deposit?: number;
}

export interface CustomerCt01State {
  kind: "no-contract" | "ready-to-create" | "draft" | "submitted";
  declaration_id: number | null;
  pdf_ready: boolean;
  room_id: number | null;
  contract_id: number | null;
}

export interface CustomerResponse {
  customer_id: number;
  full_name: string;
  phone?: string;
  email?: string;
  cccd?: string;
  date_of_birth?: string;
  gender?: string;
  place_of_origin?: string;
  address?: string;
  permanent_address?: string;
  account_id?: number;
  created_date?: string;
  ct01_state?: CustomerCt01State;
}

export interface CustomerCreate {
  full_name: string;
  phone?: string;
  email?: string;
  cccd?: string;
  date_of_birth?: string;
  gender?: string;
  place_of_origin?: string;
  address?: string;
  permanent_address?: string;
  account_id?: number;
  auto_contract?: AutoContractData;
}

export interface CustomerUpdate {
  full_name?: string;
  phone?: string;
  email?: string;
  cccd?: string;
  date_of_birth?: string;
  gender?: string;
  place_of_origin?: string;
  address?: string;
  permanent_address?: string;
}
