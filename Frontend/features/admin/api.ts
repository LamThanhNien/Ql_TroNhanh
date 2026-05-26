import { api } from "@/lib/api";
import type { APIResponse } from "@/features/shared/types";

export interface LandlordSummary {
  account_id: number;
  username: string;
  full_name: string;
  tax_code: string | null;
  house_address: string | null;
  status: number;
  room_count: number;
  occupied_rate: number;
  created_date: string | null;
}

export interface CreateLandlordPayload {
  username: string;
  full_name: string;
  tax_code: string;
  house_address: string;
  phone?: string;
  email?: string;
  cccd?: string;
}

export interface CreateLandlordResponse {
  account_id: number;
  username: string;
  temp_password: string;
  must_change_on_first_login: boolean;
}

export interface ImpersonateResponse {
  access_token: string;
  token_type: string;
  impersonate_landlord_id: number;
  impersonate_session_id: string;
}

export interface AdminStats {
  total_landlords: number;
  total_landlords_active: number;
  total_landlords_locked: number;
  total_rooms: number;
  total_rooms_occupied: number;
}

export const adminApi = {
  stats: () => api.get<APIResponse<AdminStats>>("/admin/stats"),
  listLandlords: (params?: { search?: string; status?: number; page?: number; page_size?: number }) =>
    api.get<APIResponse<{ items: LandlordSummary[]; total: number }>>(
      "/admin/landlords",
      { params },
    ),
  getLandlord: (id: number) =>
    api.get<APIResponse>(`/admin/landlords/${id}`),
  createLandlord: (body: CreateLandlordPayload) =>
    api.post<APIResponse<CreateLandlordResponse>>("/admin/landlords", body),
  lockLandlord: (id: number, locked: boolean, reason?: string) =>
    api.patch(`/admin/landlords/${id}/lock`, { locked, reason }),
  resetPassword: (id: number) =>
    api.post<APIResponse<{ temp_password: string }>>(
      `/admin/landlords/${id}/reset-password`,
    ),
  impersonate: (id: number) =>
    api.post<APIResponse<ImpersonateResponse>>(`/admin/impersonate/${id}`),
  exitImpersonate: () => api.post("/admin/impersonate/exit"),
  auditLog: (params?: { landlord_id?: number; action?: string; page?: number; page_size?: number }) =>
    api.get<APIResponse>("/admin/audit", { params }),
  getLandlordConfig: (id: number) =>
    api.get(`/admin/landlords/${id}/config`),
  updateLandlordConfig: (id: number, body: Record<string, unknown>) =>
    api.put(`/admin/landlords/${id}/config`, body),
};
