"use client";

import { useEffect } from "react";
import { OnboardingStepper } from "@/features/onboarding/components/OnboardingStepper";
import { useStartOnboarding } from "@/features/onboarding/api/onboardingApi";
import { Step1Rooms } from "@/features/onboarding/components/Step1Rooms";
import { Step2Services } from "@/features/onboarding/components/Step2Services";
import { Step3Tenants } from "@/features/onboarding/components/Step3Tenants";
import { Step4Contracts } from "@/features/onboarding/components/Step4Contracts";
import { Step5BaselineDebt } from "@/features/onboarding/components/Step5BaselineDebt";
import { CommitSummary } from "@/features/onboarding/components/CommitSummary";

export default function OnboardingPage() {
  const start = useStartOnboarding();

  useEffect(() => {
    if (!start.data && !start.isPending) start.mutate();
  }, [start]);

  if (!start.data) return <div className="p-8">Đang khởi tạo onboarding…</div>;
  const session = start.data;

  return (
    <div className="max-w-5xl mx-auto p-6">
      <h1 className="text-2xl font-semibold mb-2">Onboarding chủ trọ có sẵn</h1>
      <p className="text-slate-600 mb-6">
        Nhập phòng, khách hiện thuê, hợp đồng giấy, số công-tơ và công nợ treo.
      </p>
      <OnboardingStepper current={session.current_step} />
      {session.current_step === 1 && <Step1Rooms session={session} />}
      {session.current_step === 2 && <Step2Services session={session} />}
      {session.current_step === 3 && <Step3Tenants session={session} />}
      {session.current_step === 4 && <Step4Contracts session={session} />}
      {session.current_step === 5 && (
        <>
          <Step5BaselineDebt session={session} />
          <CommitSummary session={session} />
        </>
      )}
    </div>
  );
}
