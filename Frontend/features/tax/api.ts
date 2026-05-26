import { api } from "@/lib/api";
import type { APIResponse } from "@/features/shared/types";

export interface ContractRevenue {
  contract_id: number;
  room_number: string;
  customer_name: string | null;
  subtotal: number;
  vat_passthrough: number;
  paid_amount: number;
}

export interface TaxSummary {
  year: number;
  quarter: number | null;
  threshold: number;
  vat_rate: number;
  pit_rate: number;
  pit_basis: "EXCESS" | "FULL";
  business_code: "55203" | "5520" | "5590";
  business_name: string;
  primary_form: "01/CNKD";
  appendix_forms: string[];
  law_reference: string;
  revenue_subtotal: number;
  vat_passthrough_collected: number;
  above_threshold: boolean;
  vat_owed: number;
  pit_owed: number;
  total_tax_owed: number;
  progress_to_threshold: number;
  is_first_declaration: boolean;
  first_declaration_date: string | null;
  first_declaration_no: string | null;
  suggested_kind: "FIRST" | "SUPPLEMENT";
  contracts: ContractRevenue[];
}

export const taxApi = {
  summary: (params: { year: number; quarter?: number }) =>
    api.get<APIResponse>("/tax/summary", { params }),
  downloadPrimary: (params: { year: number; quarter?: number }) =>
    api.get<Blob>("/tax/declaration/primary.pdf", { params, responseType: "blob" }),
  downloadNonTaxableCnkd: (params: { year: number; quarter?: number }) =>
    api.get<Blob>("/tax/declaration/01-tkn-cnkd.pdf", { params, responseType: "blob" }),
  downloadRevenueCsv: (params: { year: number }) =>
    api.get<Blob>("/tax/revenue.csv", { params, responseType: "blob" }),
};
