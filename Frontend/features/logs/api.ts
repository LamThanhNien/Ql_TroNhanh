import { api } from "@/lib/api";
import type { APIResponse } from "@/features/shared/types";

export const logsApi = {
  list: (params?: Record<string, unknown>) =>
    api.get<APIResponse>("/logs", { params }),
};
