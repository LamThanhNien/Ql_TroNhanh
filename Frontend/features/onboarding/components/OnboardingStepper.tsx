"use client";

const STEPS = [
  { n: 1, label: "Nhà & Phòng" },
  { n: 2, label: "Dịch vụ" },
  { n: 3, label: "Khách thuê" },
  { n: 4, label: "Hợp đồng" },
  { n: 5, label: "Số đầu kỳ & Nợ" },
];

export function OnboardingStepper({ current }: { current: number }) {
  return (
    <ol className="flex items-center justify-between gap-2 mb-8">
      {STEPS.map((s) => {
        const done = current > s.n;
        const active = current === s.n;
        return (
          <li
            key={s.n}
            className={`flex-1 px-3 py-2 rounded-md text-sm font-medium border ${
              active
                ? "bg-blue-50 border-blue-500 text-blue-700"
                : done
                ? "bg-green-50 border-green-400 text-green-700"
                : "bg-slate-50 border-slate-200 text-slate-500"
            }`}
          >
            <div className="text-xs">Bước {s.n}</div>
            <div>{s.label}</div>
          </li>
        );
      })}
    </ol>
  );
}
