import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { utilitiesApi } from "./api";
import type { SoDienNuocResponse } from "./types";

export function useUtilities(params?: Record<string, unknown>) {
  return useQuery({
    queryKey: ["utilities", params],
    queryFn: async () => {
      const { data } = await utilitiesApi.list(params);
      return { items: data.data as SoDienNuocResponse[], pagination: data.pagination };
    },
  });
}

export function useUtilitiesByPeriod(
  month: number | null,
  year: number | null,
) {
  const enabled =
    typeof month === "number" &&
    typeof year === "number" &&
    month >= 1 &&
    month <= 12 &&
    year > 2000;
  return useQuery({
    queryKey: ["utilities", "by-period", month, year],
    queryFn: async () => {
      const { data } = await utilitiesApi.list({ month, year, page_size: 500 });
      return data.data as SoDienNuocResponse[];
    },
    enabled,
    staleTime: 30_000,
  });
}

export function useCreateUtility() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: unknown) => utilitiesApi.create(data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["utilities"] }),
  });
}

export function useUpdateUtility() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: unknown }) => utilitiesApi.update(id, data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["utilities"] }),
  });
}

export function useDeleteUtility() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => utilitiesApi.delete(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["utilities"] }),
  });
}

export function useBulkCreateUtilities() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: unknown) => utilitiesApi.bulkCreate(data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["utilities"] }),
  });
}

export function useImportUtilityExcel() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (file: File) => utilitiesApi.importExcel(file),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["utilities"] }),
  });
}

export function useConfirmIotUtility() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => utilitiesApi.confirmIot(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["utilities"] }),
  });
}
