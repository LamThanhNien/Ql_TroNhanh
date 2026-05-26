"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useUpdateStep, type OnboardingSession } from "@/features/onboarding/api/onboardingApi";

type RoomRow = {
  room_number: string;
  price: number;
  area: number | null;
  status: 0 | 1 | 2;
};

const STATUS_OPTIONS = [
  { v: 0, label: "Trống" },
  { v: 1, label: "Đang thuê" },
  { v: 2, label: "Bảo trì" },
];

export function Step1Rooms({ session }: { session: OnboardingSession }) {
  const initial = (session.payload.rooms as RoomRow[]) ?? [];
  const [rows, setRows] = useState<RoomRow[]>(
    initial.length ? initial : [{ room_number: "", price: 0, area: null, status: 0 }]
  );
  const update = useUpdateStep(session.id);

  const addRow = () =>
    setRows([...rows, { room_number: "", price: 0, area: null, status: 0 }]);

  const patch = (i: number, p: Partial<RoomRow>) => {
    setRows(rows.map((r, idx) => (idx === i ? { ...r, ...p } : r)));
  };

  const submit = () => {
    update.mutate({ next_step: 2, payload_patch: { rooms: rows } });
  };

  return (
    <div className="space-y-4">
      <h2 className="text-lg font-semibold">Bước 1: Khai báo phòng</h2>
      <table className="w-full text-sm">
        <thead>
          <tr className="text-left bg-slate-100">
            <th className="p-2">Số phòng</th>
            <th className="p-2">Giá (đ)</th>
            <th className="p-2">Diện tích (m²)</th>
            <th className="p-2">Trạng thái</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i} className="border-b">
              <td className="p-2"><Input value={r.room_number}
                onChange={(e) => patch(i, { room_number: e.target.value })} /></td>
              <td className="p-2"><Input type="number" value={r.price}
                onChange={(e) => patch(i, { price: Number(e.target.value) })} /></td>
              <td className="p-2"><Input type="number" value={r.area ?? ""}
                onChange={(e) => patch(i, { area: e.target.value ? Number(e.target.value) : null })} /></td>
              <td className="p-2">
                <select value={r.status}
                  onChange={(e) => patch(i, { status: Number(e.target.value) as 0 | 1 | 2 })}
                  className="border rounded px-2 py-1">
                  {STATUS_OPTIONS.map((o) => (
                    <option key={o.v} value={o.v}>{o.label}</option>
                  ))}
                </select>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="flex gap-2">
        <Button variant="outline" onClick={addRow}>+ Thêm phòng</Button>
        <Button onClick={submit} disabled={update.isPending || rows.length === 0}>
          Tiếp tục →
        </Button>
      </div>
    </div>
  );
}
