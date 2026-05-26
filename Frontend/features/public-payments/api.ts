import { api } from "@/lib/api";
import type { APIResponse } from "@/features/shared/types";

export const publicPaymentsApi = {
  search: (phone: string) =>
    api.post<APIResponse>("/public-payments/search", { phone }),
  billDetail: (billId: number, phone: string) =>
    api.get<APIResponse>(`/public-payments/bills/${billId}`, { params: { phone } }),
  billPaymentQr: (billId: number, phone: string) =>
    api.get<APIResponse>(`/public-payments/bills/${billId}/payment-qr`, {
      params: { phone },
    }),
};
