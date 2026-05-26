import { api } from "@/lib/api";
import type { APIResponse } from "@/features/shared/types";
import type { LandlordProfileUpdate } from "./types";

export const landlordProfileApi = {
  get: () => api.get<APIResponse>("/landlord-profile"),
  update: (data: LandlordProfileUpdate) =>
    api.put<APIResponse>("/landlord-profile", data),
};
