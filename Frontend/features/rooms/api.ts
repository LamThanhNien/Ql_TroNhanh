import { api } from "@/lib/api";
import type { APIResponse } from "@/features/shared/types";

export const roomsApi = {
  list: (params?: Record<string, unknown>) =>
    api.get<APIResponse>("/rooms", { params }),
  get: (id: number) => api.get<APIResponse>(`/rooms/${id}`),
  listTenants: (id: number) => api.get<APIResponse>(`/rooms/${id}/tenants`),
  create: (data: unknown) => api.post<APIResponse>("/rooms", data),
  update: (id: number, data: unknown) => api.put<APIResponse>(`/rooms/${id}`, data),
  delete: (id: number) => api.delete<APIResponse>(`/rooms/${id}`),
  updateStatus: (id: number, status: number) =>
    api.patch<APIResponse>(`/rooms/${id}/status`, { status }),
  listImages: (roomId: number) => api.get<APIResponse>(`/rooms/${roomId}/images`),
  uploadImage: (roomId: number, file: File, isPrimary = false) => {
    const formData = new FormData();
    formData.append("file", file);
    if (isPrimary) formData.append("is_primary", "true");
    return api.post<APIResponse>(`/rooms/${roomId}/images`, formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
  },
  setPrimaryImage: (roomId: number, imageId: number) =>
    api.patch<APIResponse>(`/rooms/${roomId}/images/${imageId}/primary`),
  deleteImage: (roomId: number, imageId: number) =>
    api.delete<APIResponse>(`/rooms/${roomId}/images/${imageId}`),
};
