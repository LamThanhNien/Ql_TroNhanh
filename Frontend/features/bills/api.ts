import { api } from "@/lib/api";
import type { APIResponse } from "@/features/shared/types";

export const billsApi = {
  list: (params?: Record<string, unknown>) =>
    api.get<APIResponse>("/bills", { params }),
  get: (id: number) => api.get<APIResponse>(`/bills/${id}`),
  generate: (data: unknown) => api.post<APIResponse>("/bills/generate", data),
  update: (id: number, data: unknown) => api.put<APIResponse>(`/bills/${id}`, data),
  delete: (id: number) => api.delete<APIResponse>(`/bills/${id}`),
  sendNotification: (id: number) =>
    api.post<APIResponse>(`/bills/${id}/send-notification`),
  export: (id: number, format: "pdf" | "csv") =>
    api.get<Blob>(`/bills/${id}/export`, {
      params: { format },
      responseType: "blob",
    }),
  exportBulk: (params: {
    format: "pdf" | "csv";
    scope: "month" | "quarter" | "year";
    year: number;
    month?: number;
    quarter?: number;
  }) =>
    api.get<Blob>("/bills/export-bulk", {
      params,
      responseType: "blob",
    }),
  signInvoice: (id: number) => api.post<APIResponse>(`/bills/${id}/sign`),
  cancelSignature: (id: number, reason?: string) =>
    api.post<APIResponse>(`/bills/${id}/cancel-signature`, undefined, {
      params: reason ? { reason } : undefined,
    }),
  downloadXml: (id: number) =>
    api.get<Blob>(`/bills/${id}/xml`, { responseType: "blob" }),
  verifySignature: (id: number) =>
    api.get<APIResponse>(`/bills/${id}/verify-signature`),
};
