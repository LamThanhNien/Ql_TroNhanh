import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { paymentsApi } from "./api";
import type { PaymentResponse } from "./types";

export function usePayments(params?: Record<string, unknown>) {
  return useQuery({
    queryKey: ["payments", params],
    queryFn: async () => {
      const { data } = await paymentsApi.list(params);
      return { items: data.data as PaymentResponse[], pagination: data.pagination };
    },
  });
}

export function useCreatePayment() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: unknown) => paymentsApi.create(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["payments"] });
      qc.invalidateQueries({ queryKey: ["bills"] });
    },
  });
}

export function useConfirmPayment() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => paymentsApi.confirm(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["payments"] });
      qc.invalidateQueries({ queryKey: ["bills"] });
    },
  });
}

export function useCancelPayment() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => paymentsApi.cancel(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["payments"] });
      qc.invalidateQueries({ queryKey: ["bills"] });
    },
  });
}
