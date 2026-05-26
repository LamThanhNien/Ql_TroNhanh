export interface LandlordCertificateResponse {
  cert_id: number;
  account_id: number;
  subject_dn?: string | null;
  issuer_dn?: string | null;
  serial?: string | null;
  valid_from?: string | null;
  valid_to?: string | null;
  uploaded_at?: string | null;
}
