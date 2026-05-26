import { api } from "@/lib/api";
import type { APIResponse } from "@/features/shared/types";

export const authApi = {
  login: (username: string, password: string) =>
    api.post<APIResponse>("/auth/login", { username, password }),
  logout: () => api.post<APIResponse>("/auth/logout"),
  refresh: () => api.post<APIResponse>("/auth/refresh", {}),
  me: () => api.get<APIResponse>("/auth/me"),
  changePassword: (old_password: string, new_password: string) =>
    api.put<APIResponse>("/auth/change-password", { old_password, new_password }),
};
