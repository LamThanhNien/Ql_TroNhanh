"use client";

import { Button } from "@/components/ui/button";
import { useUpdateStep, type OnboardingSession } from "@/features/onboarding/api/onboardingApi";

export function Step2Services({ session }: { session: OnboardingSession }) {
  const update = useUpdateStep(session.id);
  const submit = () =>
    update.mutate({ next_step: 3, payload_patch: { services: [] } });

  return (
    <div className="space-y-4">
      <h2 className="text-lg font-semibold">Bước 2: Dịch vụ &amp; Cấu hình</h2>
      <p className="text-slate-600">
        NCKH demo: dùng cấu hình mặc định (điện 3500đ, nước 15000đ, không e-invoice, IoT MANUAL).
        Phase 1 sẽ mở giao diện chỉnh chi tiết.
      </p>
      <Button onClick={submit} disabled={update.isPending}>Tiếp tục →</Button>
    </div>
  );
}
