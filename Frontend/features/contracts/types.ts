export interface ContractResponse {
  contract_id: number;
  customer_id: number;
  customer_name?: string | null;
  room_id: number;
  room_number?: string | null;
  start_date: string;
  end_date: string;
  deposit: number;
  status: number;
  note?: string;
  tax_mode?: "LANDLORD_BEARS" | "TENANT_PASSTHROUGH";
  created_date?: string;
}

export interface ContractCreate {
  customer_id: number;
  room_id: number;
  start_date: string;
  end_date: string;
  deposit?: number;
  note?: string;
  tax_mode?: "LANDLORD_BEARS" | "TENANT_PASSTHROUGH";
}

export interface ContractUpdate {
  start_date?: string;
  end_date?: string;
  deposit?: number;
  note?: string;
  tax_mode?: "LANDLORD_BEARS" | "TENANT_PASSTHROUGH";
}

export interface ContractRenew {
  new_end_date: string;
  new_price?: number;
  note?: string;
}

