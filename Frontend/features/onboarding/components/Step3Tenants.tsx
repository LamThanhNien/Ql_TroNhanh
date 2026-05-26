"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useUpdateStep, type OnboardingSession } from "@/features/onboarding/api/onboardingApi";

type Tenant = {
  room_number: string;
  full_name: string;
  phone: string;
  cccd: string;
};

export function Step3Tenants({ session }: { session: OnboardingSession }) {
  const rooms = (session.payload.rooms as Array<{ room_number: string; status: number }>) ?? [];
  const rentedRooms = rooms.filter((r) => r.status === 1);
  const initial = (session.payload.tenants as Tenant[]) ?? [];
  const [tenants, setTenants] = useState<Tenant[]>(
    initial.length
      ? initial
      : rentedRooms.map((r) => ({ room_number: r.room_number, full_name: "", phone: "", cccd: "" }))
  );
  const update = useUpdateStep(session.id);

  const patch = (i: number, p: Partial<Tenant>) =>
    setTenants(tenants.map((t, idx) => (idx === i ? { ...t, ...p } : t)));

  const submit = () =>
    update.mutate({ next_step: 4, payload_patch: { tenants } });

  if (rentedRooms.length === 0) {
    return (
      <div className="space-y-4">
        <h2 className="text-lg font-semibold">Bước 3: Khách thuê</h2>
        <p className="text-slate-600">Không có phòng RENTED — bỏ qua bước này.</p>
        <Button onClick={() => update.mutate({ next_step: 4, payload_patch: { tenants: [] } })}>
          Tiếp tục →
        </Button>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <h2 className="text-lg font-semibold">Bước 3: Khách thuê hiện tại</h2>
      <p className="text-slate-600 text-sm">
        Tài khoản app sẽ tự tạo (password = SĐT, tenant phải đổi khi đăng nhập lần đầu).
      </p>
      <table className="w-full text-sm">
        <thead>
          <tr className="text-left bg-slate-100">
            <th className="p-2">Phòng</th>
            <th className="p-2">Họ tên</th>
            <th className="p-2">SĐT</th>
            <th className="p-2">CCCD</th>
          </tr>
        </thead>
        <tbody>
          {tenants.map((t, i) => (
            <tr key={i} className="border-b">
              <td className="p-2 font-mono">{t.room_number}</td>
              <td className="p-2"><Input value={t.full_name}
                onChange={(e) => patch(i, { full_name: e.target.value })} /></td>
              <td className="p-2"><Input value={t.phone}
                onChange={(e) => patch(i, { phone: e.target.value })} /></td>
              <td className="p-2"><Input value={t.cccd}
                onChange={(e) => patch(i, { cccd: e.target.value })} /></td>
            </tr>
          ))}
        </tbody>
      </table>
      <Button onClick={submit} disabled={update.isPending}>Tiếp tục →</Button>
    </div>
  );
}
