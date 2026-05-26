import { api } from "@/lib/api";
import type { APIResponse } from "@/features/shared/types";

export const contractsApi = {
  list: (params?: Record<string, unknown>) =>
    api.get<APIResponse>("/contracts", { params }),
  get: (id: number) => api.get<APIResponse>(`/contracts/${id}`),
  create: (data: unknown) => api.post<APIResponse>("/contracts", data),
  update: (id: number, data: unknown) => api.put<APIResponse>(`/contracts/${id}`, data),
  terminate: (id: number) => api.post<APIResponse>(`/contracts/${id}/terminate`),
  renew: (id: number, data: unknown) =>
    api.post<APIResponse>(`/contracts/${id}/renew`, data),
  cancel: (id: number) => api.patch<APIResponse>(`/contracts/${id}/cancel`),
  delete: (id: number) => api.delete<APIResponse>(`/contracts/${id}`),
  signatureStatus: (id: number) =>
    api.get<APIResponse>(`/contracts/${id}/signature-status`),
  sign: (id: number, data: unknown) =>
    api.post<APIResponse>(`/contracts/${id}/sign`, data),
  verifySignature: (id: number, data: unknown) =>
    api.post<APIResponse>(`/contracts/${id}/verify-signature`, data),
  resendOtp: (id: number) =>
    api.post<APIResponse>(`/contracts/${id}/resend-otp`),
  autoSign: (id: number) =>
    api.post<APIResponse>(`/contracts/${id}/auto-sign`),
};
