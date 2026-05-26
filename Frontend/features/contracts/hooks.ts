import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { contractsApi } from "./api";
import type { ContractResponse } from "./types";

export function useContracts(
  params?: Record<string, unknown>,
  options?: { enabled?: boolean },
) {
  return useQuery({
    queryKey: ["contracts", params],
    queryFn: async () => {
      const { data } = await contractsApi.list(params);
      return { items: data.data as ContractResponse[], pagination: data.pagination };
    },
    enabled: options?.enabled ?? true,
  });
}

export function useContract(id: number) {
  return useQuery({
    queryKey: ["contracts", id],
    queryFn: async () => {
      const { data } = await contractsApi.get(id);
      return data.data as ContractResponse;
    },
    enabled: !!id,
  });
}

export function useTerminateContract() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => contractsApi.terminate(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["contracts"] });
      qc.invalidateQueries({ queryKey: ["rooms"] });
    },
  });
}

export function useRenewContract() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: unknown }) => contractsApi.renew(id, data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["contracts"] }),
  });
}

export function useCancelContract() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => contractsApi.cancel(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["contracts"] });
      qc.invalidateQueries({ queryKey: ["rooms"] });
    },
  });
}

export function useDeleteContract() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => contractsApi.delete(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["contracts"] }),
  });
}

export function useSignContract() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, signatureImage }: { id: number; signatureImage: string }) =>
      contractsApi.sign(id, { signature_image: signatureImage }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["contracts"] }),
  });
}

export function useVerifySignature() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, otpCode }: { id: number; otpCode: string }) =>
      contractsApi.verifySignature(id, { otp_code: otpCode }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["contracts"] });
      qc.invalidateQueries({ queryKey: ["rooms"] });
    },
  });
}

export function useResendOtp() {
  return useMutation({
    mutationFn: (id: number) => contractsApi.resendOtp(id),
  });
}

export function useAutoSignContract() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => contractsApi.autoSign(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["contracts"] }),
  });
}

