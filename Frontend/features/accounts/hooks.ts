import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { accountsApi } from "./api";
import type { AccountResponse } from "./types";

export function useAccounts(params?: Record<string, unknown>) {
  return useQuery({
    queryKey: ["accounts", params],
    queryFn: async () => {
      const { data } = await accountsApi.list(params);
      return { items: data.data as AccountResponse[], pagination: data.pagination };
    },
  });
}

export function useAccount(id: number) {
  return useQuery({
    queryKey: ["accounts", id],
    queryFn: async () => {
      const { data } = await accountsApi.get(id);
      return data.data as AccountResponse;
    },
    enabled: !!id,
  });
}

export function useCreateAccount() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: unknown) => accountsApi.create(data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["accounts"] }),
  });
}

export function useUpdateAccount() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: unknown }) => accountsApi.update(id, data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["accounts"] }),
  });
}

export function useUpdateAccountStatus() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, status }: { id: number; status: number }) => accountsApi.updateStatus(id, status),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["accounts"] }),
  });
}

export function useToggleAccountIot() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, iot_enabled }: { id: number; iot_enabled: number }) =>
      accountsApi.toggleIot(id, iot_enabled),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["accounts"] });
      qc.invalidateQueries({ queryKey: ["iot", "assignment-status"] });
    },
  });
}
