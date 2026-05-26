"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useUpdateStep, type OnboardingSession } from "@/features/onboarding/api/onboardingApi";

type Contract = {
  room_number: string;
  import_mode: "LEGACY_PAPER" | "DIGITAL";
  start_date: string;
  end_date: string;
  deposit: number;
  legacy_paper_url: string | null;
};

export function Step4Contracts({ session }: { session: OnboardingSession }) {
  const tenants = (session.payload.tenants as Array<{ room_number: string }>) ?? [];
  const initial = (session.payload.contracts as Contract[]) ?? [];
  const [contracts, setContracts] = useState<Contract[]>(
    initial.length
      ? initial
      : tenants.map((t) => ({
          room_number: t.room_number,
          import_mode: "LEGACY_PAPER",
          start_date: "",
          end_date: "",
          deposit: 0,
          legacy_paper_url: null,
        }))
  );
  const update = useUpdateStep(session.id);

  const patch = (i: number, p: Partial<Contract>) =>
    setContracts(contracts.map((c, idx) => (idx === i ? { ...c, ...p } : c)));

  const submit = () =>
    update.mutate({ next_step: 5, payload_patch: { contracts } });

  if (contracts.length === 0) {
    return (
      <div>
        <h2 className="text-lg font-semibold">Bước 4: Hợp đồng</h2>
        <p className="text-slate-600">Không có khách thuê → bỏ qua.</p>
        <Button onClick={() => update.mutate({ next_step: 5, payload_patch: { contracts: [] } })}>
          Tiếp tục →
        </Button>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <h2 className="text-lg font-semibold">Bước 4: Hợp đồng</h2>
      {contracts.map((c, i) => (
        <div key={i} className="border rounded p-4 space-y-2">
          <div className="font-medium">Phòng {c.room_number}</div>
          <div className="flex gap-4">
            <label className="flex items-center gap-2">
              <input type="radio" checked={c.import_mode === "LEGACY_PAPER"}
                onChange={() => patch(i, { import_mode: "LEGACY_PAPER" })} />
              Hợp đồng giấy cũ (LEGACY)
            </label>
            <label className="flex items-center gap-2">
              <input type="radio" checked={c.import_mode === "DIGITAL"}
                onChange={() => patch(i, { import_mode: "DIGITAL" })} />
              Ký số trên app (DIGITAL)
            </label>
          </div>
          <div className="grid grid-cols-3 gap-3">
            <label className="text-sm">Bắt đầu
              <Input type="date" value={c.start_date}
                onChange={(e) => patch(i, { start_date: e.target.value })} />
            </label>
            <label className="text-sm">Kết thúc
              <Input type="date" value={c.end_date}
                onChange={(e) => patch(i, { end_date: e.target.value })} />
            </label>
            <label className="text-sm">Tiền cọc (đ)
              <Input type="number" value={c.deposit}
                onChange={(e) => patch(i, { deposit: Number(e.target.value) })} />
            </label>
          </div>
        </div>
      ))}
      <Button onClick={submit} disabled={update.isPending}>Tiếp tục →</Button>
    </div>
  );
}
