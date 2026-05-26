import { api } from "@/lib/api";
import type { APIResponse } from "@/features/shared/types";

export const accountsApi = {
  list: (params?: Record<string, unknown>) =>
    api.get<APIResponse>("/accounts", { params }),
  get: (id: number) => api.get<APIResponse>(`/accounts/${id}`),
  create: (data: unknown) => api.post<APIResponse>("/accounts", data),
  update: (id: number, data: unknown) =>
    api.put<APIResponse>(`/accounts/${id}`, data),
  updateStatus: (id: number, status: number) =>
    api.patch<APIResponse>(`/accounts/${id}/status`, { status }),
  toggleIot: (id: number, iot_enabled: number) =>
    api.patch<APIResponse>(`/accounts/${id}/iot-enabled`, { iot_enabled }),
};
