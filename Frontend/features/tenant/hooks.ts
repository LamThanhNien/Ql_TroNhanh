import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { tenantApi } from "./api";
import { extractData } from "@/lib/api";

export interface ContractPreviewData {
  contract: {
    contract_id: number;
    start_date: string;
    end_date: string;
    deposit: number;
    status: number;
    note?: string;
    duration_months: number;
  };
  room: {
    room_id: number;
    room_number: string;
    price: number;
    area?: number;
    address?: string;
  };
  tenant: {
    full_name: string;
    cccd?: string;
    address?: string;
    phone?: string;
  };
  landlord: {
    full_name?: string;
    cccd?: string;
    cccd_issue_date?: string;
    cccd_issue_place?: string;
    address?: string;
    house_address?: string;
  };
}

export function useTenantSignContract() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ contractId, signatureImage }: { contractId: number; signatureImage: string }) =>
      tenantApi.signContract(contractId, { signature_image: signatureImage }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["tenant"] });
    },
  });
}

export function useTenantVerifySignature() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ contractId, otpCode }: { contractId: number; otpCode: string }) =>
      tenantApi.verifySignature(contractId, { otp_code: otpCode }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["tenant"] });
    },
  });
}

export function useContractPreview(contractId: number) {
  return useQuery({
    queryKey: ["tenant", "contract-preview", contractId],
    queryFn: () =>
      tenantApi.contractPreview(contractId).then(extractData<ContractPreviewData>),
    enabled: !!contractId,
  });
}
