import { api } from "@/lib/api";
import type { APIResponse } from "@/features/shared/types";

export const paymentsApi = {
  list: (params?: Record<string, unknown>) =>
    api.get<APIResponse>("/payments", { params }),
  create: (data: unknown) => api.post<APIResponse>("/payments", data),
  confirm: (id: number) => api.patch<APIResponse>(`/payments/${id}/confirm`),
  cancel: (id: number) => api.patch<APIResponse>(`/payments/${id}/cancel`),
};
