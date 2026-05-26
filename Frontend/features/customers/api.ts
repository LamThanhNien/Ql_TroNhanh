import { api } from "@/lib/api";
import type { APIResponse } from "@/features/shared/types";

export const customersApi = {
  list: (params?: Record<string, unknown>) =>
    api.get<APIResponse>("/customers", { params }),
  get: (id: number) => api.get<APIResponse>(`/customers/${id}`),
  create: (data: unknown) => api.post<APIResponse>("/customers", data),
  update: (id: number, data: unknown) => api.put<APIResponse>(`/customers/${id}`, data),
  delete: (id: number) => api.delete<APIResponse>(`/customers/${id}`),
};
