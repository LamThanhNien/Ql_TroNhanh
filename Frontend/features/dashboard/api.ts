import { api } from "@/lib/api";
import type { APIResponse } from "@/features/shared/types";

export const dashboardApi = {
  summary: () => api.get<APIResponse>("/dashboard/summary"),
  revenue: (params?: Record<string, unknown>) =>
    api.get<APIResponse>("/dashboard/revenue", { params }),
  roomStatus: () => api.get<APIResponse>("/dashboard/room-status"),
  utilityChart: (params?: Record<string, unknown>) =>
    api.get<APIResponse>("/dashboard/utility-chart", { params }),
  unpaidSummary: () => api.get<APIResponse>("/dashboard/unpaid-summary"),
};
