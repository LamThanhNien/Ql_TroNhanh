import { api } from "@/lib/api";
import type { APIResponse } from "@/features/shared/types";

export const configApi = {
  get: () => api.get<APIResponse>("/config"),
  update: (data: unknown) => api.put<APIResponse>("/config", data),
  updateMeterMode: (meter_mode: "MANUAL" | "IOT") =>
    api.patch<APIResponse>("/config/meter-mode", { meter_mode }),
};
