import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { billsApi } from "./api";
import type { BillResponse } from "./types";

export function useBills(params?: Record<string, unknown>) {
  return useQuery({
    queryKey: ["bills", params],
    queryFn: async () => {
      const { data } = await billsApi.list(params);
      return { items: data.data as BillResponse[], pagination: data.pagination };
    },
  });
}

export function useBill(id: number) {
  return useQuery({
    queryKey: ["bills", id],
    queryFn: async () => {
      const { data } = await billsApi.get(id);
      return data.data as BillResponse;
    },
    enabled: !!id,
  });
}

export function useGenerateBills() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (data: unknown) => {
      const res = await billsApi.generate(data);
      return res.data?.data as unknown[] ?? [];
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ["bills"] }),
  });
}

export function useDeleteBill() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => billsApi.delete(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["bills"] }),
  });
}

export function useSendBillNotification() {
  return useMutation({
    mutationFn: (id: number) => billsApi.sendNotification(id),
  });
}

export function useSignInvoice() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => billsApi.signInvoice(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["bills"] }),
  });
}

export function useCancelInvoiceSignature() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, reason }: { id: number; reason?: string }) =>
      billsApi.cancelSignature(id, reason),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["bills"] }),
  });
}

export function useVerifyInvoiceSignature() {
  return useMutation({
    mutationFn: async (id: number) => {
      const { data } = await billsApi.verifySignature(id);
      return data.data;
    },
  });
}
