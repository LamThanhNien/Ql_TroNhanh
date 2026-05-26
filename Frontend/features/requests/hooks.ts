import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { requestsApi } from "./api";
import type { RequestResponse } from "./types";

export function useRequests(params?: Record<string, unknown>) {
  return useQuery({
    queryKey: ["requests", params],
    queryFn: async () => {
      const { data } = await requestsApi.list(params);
      return { items: data.data as RequestResponse[], pagination: data.pagination };
    },
  });
}

export function useUpdateRequestStatus() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: unknown }) => requestsApi.updateStatus(id, data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["requests"] }),
  });
}
