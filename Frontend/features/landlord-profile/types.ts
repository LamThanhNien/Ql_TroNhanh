export interface LandlordProfileResponse {
  profile_id?: number;
  full_name?: string;
  cccd?: string;
  cccd_issue_date?: string;
  cccd_issue_place?: string;
  date_of_birth?: string;
  gender?: string;
  place_of_origin?: string;
  address?: string;
  permanent_address?: string;
  phone?: string;
  email?: string;
  house_address?: string;
  has_signature?: boolean;
  tax_code?: string;
  invoice_symbol?: string;
  invoice_form?: string;
  first_declaration_date?: string | null;
  first_declaration_no?: string | null;
  has_first_declaration?: boolean;
}

export interface LandlordProfileUpdate {
  full_name?: string;
  cccd?: string;
  cccd_issue_date?: string;
  cccd_issue_place?: string;
  date_of_birth?: string;
  gender?: string;
  place_of_origin?: string;
  address?: string;
  permanent_address?: string;
  phone?: string;
  email?: string;
  house_address?: string;
  tax_code?: string;
  invoice_symbol?: string;
  invoice_form?: string;
  first_declaration_date?: string;
  first_declaration_no?: string;
}
