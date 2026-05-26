export interface PaymentResponse {
  payment_id: number;
  bill_id: number;
  amount_paid: number;
  payment_method?: string;
  status: number;
  transaction_ref?: string;
  note?: string;
  created_date?: string;
}

export interface PaymentCreate {
  bill_id: number;
  amount_paid: number;
  payment_method?: string;
  note?: string;
}
