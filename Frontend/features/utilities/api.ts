import { api } from "@/lib/api";
import type { APIResponse } from "@/features/shared/types";

export const utilitiesApi = {
  list: (params?: Record<string, unknown>) =>
    api.get<APIResponse>("/so-dien-nuoc", { params }),
  get: (id: number) => api.get<APIResponse>(`/so-dien-nuoc/${id}`),
  create: (data: unknown) => api.post<APIResponse>("/so-dien-nuoc", data),
  update: (id: number, data: unknown) =>
    api.put<APIResponse>(`/so-dien-nuoc/${id}`, data),
  delete: (id: number) => api.delete<APIResponse>(`/so-dien-nuoc/${id}`),
  bulkCreate: (data: unknown) => api.post<APIResponse>("/so-dien-nuoc/bulk", data),
  downloadTemplate: (month: number, year: number) =>
    api.get<Blob>("/so-dien-nuoc/import-template", {
      params: { month, year },
      responseType: "blob",
    }),
  importExcel: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return api.post<APIResponse>("/so-dien-nuoc/import-excel", form, {
      headers: { "Content-Type": "multipart/form-data" },
    });
  },
  confirmIot: (id: number) =>
    api.patch<APIResponse>(`/so-dien-nuoc/${id}/confirm-iot`),
};
