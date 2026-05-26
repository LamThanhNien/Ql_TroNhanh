export interface PublicBillSummary {
  bill_id: number;
  contract_id: number;
  month: number;
  year: number;
  total_amount: number;
  due_date?: string | null;
  paid: number;
  customer_id: number;
  customer_name: string;
  room_id: number;
  room_number: string;
  contract_status: number;
}

export interface PublicPaymentLookupResponse {
  phone: string;
  total_unpaid_bills: number;
  total_unpaid_amount: number;
  bills: PublicBillSummary[];
}

export interface PublicBillDetailItem {
  detail_id: number;
  type: string;
  description?: string | null;
  quantity: number;
  unit_price: number;
  amount: number;
}

export interface PublicBillPaymentItem {
  payment_id: number;
  amount_paid: number;
  payment_method?: string | null;
  status?: number | null;
  created_date?: string | null;
}

export interface PublicBillDetailResponse {
  bill_id: number;
  contract_id: number;
  month: number;
  year: number;
  total_amount: number;
  due_date?: string | null;
  paid: number;
  customer: {
    customer_id?: number | null;
    full_name?: string | null;
    phone?: string | null;
  };
  room: {
    room_id?: number | null;
    room_number?: string | null;
  };
  details: PublicBillDetailItem[];
  payments: PublicBillPaymentItem[];
}

export interface PublicPaymentQrData {
  paid: boolean;
  qr_url: string | null;
  payment_content: string | null;
  amount?: number;
  bank_short_code?: string | null;
  bank_account_number?: string | null;
  bank_account_name?: string | null;
  message?: string | null;
}
