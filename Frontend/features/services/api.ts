import { api } from "@/lib/api";
import type { APIResponse } from "@/features/shared/types";

export const servicesApi = {
  list: (params?: Record<string, unknown>) =>
    api.get<APIResponse>("/services", { params }),
  get: (id: number) => api.get<APIResponse>(`/services/${id}`),
  create: (data: unknown) => api.post<APIResponse>("/services", data),
  update: (id: number, data: unknown) => api.put<APIResponse>(`/services/${id}`, data),
  delete: (id: number) => api.delete<APIResponse>(`/services/${id}`),
};
