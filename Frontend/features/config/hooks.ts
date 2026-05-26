import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { configApi } from "./api";
import { adminApi } from "@/features/admin/api";
import type { ConfigResponse } from "./types";

export function useConfig() {
  return useQuery({
    queryKey: ["config"],
    queryFn: async () => {
      const { data } = await configApi.get();
      return data.data as ConfigResponse;
    },
  });
}

export function useLandlordConfig(landlordId: number | null) {
  return useQuery({
    queryKey: ["config", "landlord", landlordId],
    enabled: landlordId !== null,
    queryFn: async () => {
      const { data } = await adminApi.getLandlordConfig(landlordId as number);
      return data as unknown as ConfigResponse;
    },
  });
}

export function useUpdateConfig() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: unknown) => configApi.update(data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["config"] }),
  });
}

export function useUpdateLandlordConfig(landlordId: number | null) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: Record<string, unknown>) =>
      adminApi.updateLandlordConfig(landlordId as number, data),
    onSuccess: () =>
      qc.invalidateQueries({ queryKey: ["config", "landlord", landlordId] }),
  });
}

export function useUpdateMeterMode() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (mode: "MANUAL" | "IOT") => configApi.updateMeterMode(mode),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["config"] }),
  });
}
