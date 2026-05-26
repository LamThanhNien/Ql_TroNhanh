import { api } from "@/lib/api";
import type { APIResponse } from "@/features/shared/types";

export const notificationsApi = {
  list: (params?: Record<string, unknown>) =>
    api.get<APIResponse>("/notifications", { params }),
  create: (data: unknown) => api.post<APIResponse>("/notifications", data),
  broadcast: (data: unknown) =>
    api.post<APIResponse>("/notifications/broadcast", data),
  markRead: (id: number) => api.patch<APIResponse>(`/notifications/${id}/read`),
  markAllRead: () => api.patch<APIResponse>("/notifications/read-all"),
  unreadCount: () => api.get<APIResponse>("/notifications/unread-count"),
};
