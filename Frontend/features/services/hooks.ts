import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { servicesApi } from "./api";
import type { ServiceResponse } from "./types";

export function useServices(params?: Record<string, unknown>) {
  return useQuery({
    queryKey: ["services", params],
    queryFn: async () => {
      const { data } = await servicesApi.list(params);
      return { items: data.data as ServiceResponse[], pagination: data.pagination };
    },
  });
}

export function useCreateService() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: unknown) => servicesApi.create(data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["services"] }),
  });
}

export function useUpdateService() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: unknown }) => servicesApi.update(id, data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["services"] }),
  });
}

export function useDeleteService() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => servicesApi.delete(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["services"] }),
  });
}
