import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { landlordCertificateApi } from "./api";
import type { LandlordCertificateResponse } from "./types";
import { extractData } from "@/lib/api";

export function useLandlordCertificate() {
  return useQuery({
    queryKey: ["landlord-certificate"],
    queryFn: () =>
      landlordCertificateApi
        .get()
        .then(extractData<LandlordCertificateResponse | null>),
  });
}

export function useUploadLandlordCertificate() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ file, password }: { file: File; password: string }) =>
      landlordCertificateApi.upload(file, password),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["landlord-certificate"] }),
  });
}

export function useDeleteLandlordCertificate() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => landlordCertificateApi.delete(),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["landlord-certificate"] }),
  });
}
