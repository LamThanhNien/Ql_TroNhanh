export interface BillDetailResponse {
  detail_id: number;
  type: string;
  description?: string;
  quantity: number;
  unit_price: number;
  amount: number;
}

export interface BillResponse {
  bill_id: number;
  contract_id: number;
  month: number;
  year: number;
  total_amount: number;
  subtotal_amount?: number;
  vat_amount?: number;
  due_date?: string;
  paid: number;
  signature_status?: number; // 0=Unsigned 1=Signed 2=Cancelled
  invoice_no?: string | null;
  invoice_symbol?: string | null;
  signed_at?: string | null;
  signer_cert_serial?: string | null;
  version?: number;
  created_date?: string;
  details: BillDetailResponse[];
}

export interface VerifyInvoiceSignatureResponse {
  bill_id: number;
  has_xml: boolean;
  signature_valid: boolean;
  stored_hash: string | null;
  computed_hash: string;
  hash_match: boolean;
  signer_cert_serial: string | null;
  signed_at: string | null;
  error: string | null;
}

export interface BillGenerate {
  month: number;
  year: number;
}
