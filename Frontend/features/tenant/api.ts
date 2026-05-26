import { api } from "@/lib/api";
import type { APIResponse } from "@/features/shared/types";

export const tenantApi = {
  myRoom: () => api.get<APIResponse>("/tenant/my-room"),
  myRoommates: () => api.get<APIResponse>("/tenant/my-roommates"),
  myContract: () => api.get<APIResponse>("/tenant/my-contract"),
  myBills: (params?: Record<string, unknown>) =>
    api.get<APIResponse>("/tenant/my-bills", { params }),
  myBillDetail: (id: number) => api.get<APIResponse>(`/tenant/my-bills/${id}`),
  myRequests: (params?: Record<string, unknown>) =>
    api.get<APIResponse>("/tenant/my-requests", { params }),
  createRequest: (data: unknown) =>
    api.post<APIResponse>("/tenant/my-requests", data),
  myUtilities: () => api.get<APIResponse>("/tenant/my-utilities"),
  myProfile: () => api.get<APIResponse>("/tenant/my-profile"),
  updateProfile: (data: unknown) => api.put<APIResponse>("/tenant/my-profile", data),
  signContract: (contractId: number, data: unknown) =>
    api.post<APIResponse>(`/tenant/my-contract/${contractId}/sign`, data),
  verifySignature: (contractId: number, data: unknown) =>
    api.post<APIResponse>(`/tenant/my-contract/${contractId}/verify-signature`, data),
  contractPreview: (contractId: number) =>
    api.get<APIResponse>(`/tenant/my-contract/${contractId}/preview`),
  billPaymentQr: (billId: number) =>
    api.get<APIResponse>(`/tenant/my-bills/${billId}/payment-qr`),
};
