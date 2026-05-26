"use client";

import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { useCommitOnboarding, type OnboardingSession } from "@/features/onboarding/api/onboardingApi";

export function CommitSummary({ session }: { session: OnboardingSession }) {
  const router = useRouter();
  const commit = useCommitOnboarding(session.id);
  const p = session.payload as Record<string, unknown[]>;
  const roomCount = (p.rooms ?? []).length;
  const tenantCount = (p.tenants ?? []).length;
  const contractCount = (p.contracts ?? []).length;
  const outstandingCount = (p.outstanding ?? []).length;
  const depositCount = (p.deposits ?? []).length;

  if (session.status === "COMMITTED") {
    return (
      <div className="mt-8 p-6 bg-green-50 border border-green-200 rounded">
        <h3 className="text-lg font-semibold text-green-700">Onboarding hoàn tất ✓</h3>
        <Button className="mt-3" onClick={() => router.push("/rooms")}>Sang trang phòng</Button>
      </div>
    );
  }

  return (
    <div className="mt-8 p-6 bg-slate-50 border rounded space-y-3">
      <h3 className="text-lg font-semibold">Xác nhận commit</h3>
      <ul className="text-sm text-slate-700 space-y-1">
        <li>• {roomCount} phòng (status RENTED sẽ dùng <code>Room.import_rented</code>)</li>
        <li>• {tenantCount} khách thuê + tài khoản auto-tạo</li>
        <li>• {contractCount} hợp đồng (chọn LEGACY_PAPER hoặc DIGITAL từng cái)</li>
        <li>• {outstandingCount} bill công nợ treo (không ký số)</li>
        <li>• {depositCount} payment cọc legacy (không gắn bill)</li>
      </ul>
      <Button onClick={() => commit.mutate()} disabled={commit.isPending}>
        {commit.isPending ? "Đang commit…" : "Commit toàn bộ"}
      </Button>
      {commit.isError && (
        <p className="text-red-600 text-sm">Lỗi: {(commit.error as Error).message}</p>
      )}
    </div>
  );
}
