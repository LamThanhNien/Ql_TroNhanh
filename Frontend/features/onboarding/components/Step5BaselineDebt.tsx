"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useUpdateStep, type OnboardingSession } from "@/features/onboarding/api/onboardingApi";

type Baseline = {
  room_number: string;
  month: number;
  year: number;
  electric_start: number;
  water_start: number;
};
type Outstanding = {
  room_number: string;
  month: number;
  year: number;
  total_amount: number;
  description: string;
};
type Deposit = { room_number: string; amount: number; paid_at: string };

export function Step5BaselineDebt({ session }: { session: OnboardingSession }) {
  const tenants = (session.payload.tenants as Array<{ room_number: string }>) ?? [];
  const now = new Date();
  const [baselines, setBaselines] = useState<Baseline[]>(
    (session.payload.baselines as Baseline[]) ??
    tenants.map((t) => ({
      room_number: t.room_number, month: now.getMonth() + 1, year: now.getFullYear(),
      electric_start: 0, water_start: 0,
    }))
  );
  const [outstanding, setOutstanding] = useState<Outstanding[]>(
    (session.payload.outstanding as Outstanding[]) ?? []
  );
  const [deposits, setDeposits] = useState<Deposit[]>(
    (session.payload.deposits as Deposit[]) ??
    tenants.map((t) => ({ room_number: t.room_number, amount: 0, paid_at: "" }))
  );
  const update = useUpdateStep(session.id);

  const save = () =>
    update.mutate({
      next_step: 5,
      payload_patch: { baselines, outstanding, deposits },
    });

  return (
    <div className="space-y-6 border-t pt-6">
      <h2 className="text-lg font-semibold">Bước 5: Chốt số đầu kỳ + Công nợ</h2>

      <section>
        <h3 className="font-medium mb-2">Số công-tơ hiện tại</h3>
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-slate-100 text-left">
              <th className="p-2">Phòng</th>
              <th className="p-2">Tháng</th>
              <th className="p-2">Năm</th>
              <th className="p-2">Điện (start)</th>
              <th className="p-2">Nước (start)</th>
            </tr>
          </thead>
          <tbody>
            {baselines.map((b, i) => (
              <tr key={i} className="border-b">
                <td className="p-2 font-mono">{b.room_number}</td>
                <td className="p-2 w-20"><Input type="number" value={b.month}
                  onChange={(e) => setBaselines(baselines.map((x, idx) =>
                    idx === i ? { ...x, month: Number(e.target.value) } : x))} /></td>
                <td className="p-2 w-24"><Input type="number" value={b.year}
                  onChange={(e) => setBaselines(baselines.map((x, idx) =>
                    idx === i ? { ...x, year: Number(e.target.value) } : x))} /></td>
                <td className="p-2"><Input type="number" value={b.electric_start}
                  onChange={(e) => setBaselines(baselines.map((x, idx) =>
                    idx === i ? { ...x, electric_start: Number(e.target.value) } : x))} /></td>
                <td className="p-2"><Input type="number" value={b.water_start}
                  onChange={(e) => setBaselines(baselines.map((x, idx) =>
                    idx === i ? { ...x, water_start: Number(e.target.value) } : x))} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section>
        <h3 className="font-medium mb-2">Công nợ treo (tùy chọn)</h3>
        <Button variant="outline" size="sm" onClick={() =>
          setOutstanding([...outstanding, {
            room_number: tenants[0]?.room_number ?? "",
            month: now.getMonth(), year: now.getFullYear(),
            total_amount: 0, description: "",
          }])}>+ Thêm khoản nợ</Button>
        {outstanding.map((o, i) => (
          <div key={i} className="grid grid-cols-5 gap-2 mt-2">
            <select value={o.room_number}
              onChange={(e) => setOutstanding(outstanding.map((x, idx) =>
                idx === i ? { ...x, room_number: e.target.value } : x))}
              className="border rounded px-2">
              {tenants.map((t) => <option key={t.room_number}>{t.room_number}</option>)}
            </select>
            <Input type="number" placeholder="Tháng" value={o.month}
              onChange={(e) => setOutstanding(outstanding.map((x, idx) =>
                idx === i ? { ...x, month: Number(e.target.value) } : x))} />
            <Input type="number" placeholder="Năm" value={o.year}
              onChange={(e) => setOutstanding(outstanding.map((x, idx) =>
                idx === i ? { ...x, year: Number(e.target.value) } : x))} />
            <Input type="number" placeholder="Số tiền" value={o.total_amount}
              onChange={(e) => setOutstanding(outstanding.map((x, idx) =>
                idx === i ? { ...x, total_amount: Number(e.target.value) } : x))} />
            <Input placeholder="Mô tả" value={o.description}
              onChange={(e) => setOutstanding(outstanding.map((x, idx) =>
                idx === i ? { ...x, description: e.target.value } : x))} />
          </div>
        ))}
      </section>

      <section>
        <h3 className="font-medium mb-2">Tiền cọc đã thu</h3>
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-slate-100 text-left">
              <th className="p-2">Phòng</th>
              <th className="p-2">Số tiền</th>
              <th className="p-2">Ngày thu</th>
            </tr>
          </thead>
          <tbody>
            {deposits.map((d, i) => (
              <tr key={i} className="border-b">
                <td className="p-2 font-mono">{d.room_number}</td>
                <td className="p-2"><Input type="number" value={d.amount}
                  onChange={(e) => setDeposits(deposits.map((x, idx) =>
                    idx === i ? { ...x, amount: Number(e.target.value) } : x))} /></td>
                <td className="p-2"><Input type="datetime-local" value={d.paid_at}
                  onChange={(e) => setDeposits(deposits.map((x, idx) =>
                    idx === i ? { ...x, paid_at: e.target.value } : x))} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <Button onClick={save} disabled={update.isPending}>Lưu Step 5</Button>
    </div>
  );
}
