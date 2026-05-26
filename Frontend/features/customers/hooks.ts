import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { customersApi } from "./api";
import type { CustomerResponse } from "./types";

export function useCustomers(
  params?: Record<string, unknown>,
  options?: { enabled?: boolean },
) {
  return useQuery({
    queryKey: ["customers", params],
    queryFn: async () => {
      const { data } = await customersApi.list(params);
      return { items: data.data as CustomerResponse[], pagination: data.pagination };
    },
    enabled: options?.enabled ?? true,
  });
}

export function useCustomer(id: number) {
  return useQuery({
    queryKey: ["customers", id],
    queryFn: async () => {
      const { data } = await customersApi.get(id);
      return data.data as CustomerResponse;
    },
    enabled: !!id,
  });
}

export function useCreateCustomer() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: unknown) => customersApi.create(data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["customers"] }),
  });
}

export function useUpdateCustomer() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: unknown }) => customersApi.update(id, data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["customers"] }),
  });
}

export function useDeleteCustomer() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => customersApi.delete(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["customers"] }),
  });
}
