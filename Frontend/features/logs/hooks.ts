import { useQuery } from "@tanstack/react-query";
import { logsApi } from "./api";
import type { ActivityLogResponse } from "./types";
import type { PaginationMeta } from "@/features/shared/types";
import { extractApiResponse } from "@/lib/api";

export function useLogs(params: Record<string, unknown>) {
  return useQuery({
    queryKey: ["logs", params],
    queryFn: async () => {
      const res = extractApiResponse<ActivityLogResponse[]>(await logsApi.list(params));
      return {
        items: res.data ?? [],
        pagination: res.pagination as PaginationMeta | null,
      };
    },
    staleTime: 30 * 1000,
  });
}
