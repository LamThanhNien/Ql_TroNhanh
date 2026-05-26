import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";
import type { APIResponse } from "@/features/shared/types";

export type OnboardingSession = {
  id: number;
  landlord_account_id: number;
  current_step: number;
  payload: Record<string, unknown>;
  status: "IN_PROGRESS" | "COMMITTED" | "CANCELLED";
};

export function useStartOnboarding() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async () => {
      const { data } = await api.post<APIResponse<OnboardingSession>>(
        "/onboarding/start",
      );
      return data.data as OnboardingSession;
    },
    onSuccess: (s) => qc.setQueryData(["onboarding-session"], s),
  });
}

export function useUpdateStep(sessionId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (input: {
      next_step: number;
      payload_patch: Record<string, unknown>;
    }) => {
      const { data } = await api.put<APIResponse<OnboardingSession>>(
        `/onboarding/${sessionId}/step`,
        input,
      );
      return data.data as OnboardingSession;
    },
    onSuccess: (s) => qc.setQueryData(["onboarding-session"], s),
  });
}

export function useCommitOnboarding(sessionId: number) {
  return useMutation({
    mutationFn: async () => {
      const { data } = await api.post<APIResponse<OnboardingSession>>(
        `/onboarding/${sessionId}/commit`,
      );
      return data.data as OnboardingSession;
    },
  });
}
