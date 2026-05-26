import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { landlordProfileApi } from "./api";
import type { LandlordProfileResponse } from "./types";
import { extractData } from "@/lib/api";

export function useLandlordProfile() {
  return useQuery({
    queryKey: ["landlord-profile"],
    queryFn: () =>
      landlordProfileApi.get().then(extractData<LandlordProfileResponse | null>),
    staleTime: 5 * 60 * 1000,
  });
}

export function useUpdateLandlordProfile() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: landlordProfileApi.update,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["landlord-profile"] }),
  });
}
