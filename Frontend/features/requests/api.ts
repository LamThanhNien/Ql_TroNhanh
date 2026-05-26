import { api } from "@/lib/api";
import type { APIResponse } from "@/features/shared/types";

export const requestsApi = {
  list: (params?: Record<string, unknown>) =>
    api.get<APIResponse>("/requests", { params }),
  get: (id: number) => api.get<APIResponse>(`/requests/${id}`),
  create: (data: unknown) => api.post<APIResponse>("/requests", data),
  updateStatus: (id: number, data: unknown) =>
    api.patch<APIResponse>(`/requests/${id}/status`, data),
};
