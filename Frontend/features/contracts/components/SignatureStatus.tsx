"use client";

import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

/** Contract status constants matching backend domain. */
const CONTRACT_STATUS = {
  DRAFT: 0,
  LANDLORD_SIGNED: 1,
  ACTIVE: 2,
  ENDED: 3,
  CANCELLED: 4,
} as const;

const statusConfig: Record<number, { label: string; className: string }> = {
  [CONTRACT_STATUS.DRAFT]: {
    label: "Bản nháp",
    className: "bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300",
  },
  [CONTRACT_STATUS.LANDLORD_SIGNED]: {
    label: "Chủ trọ đã ký",
    className: "bg-amber-100 text-amber-800 dark:bg-amber-900 dark:text-amber-200",
  },
  [CONTRACT_STATUS.ACTIVE]: {
    label: "Hiệu lực",
    className: "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200",
  },
  [CONTRACT_STATUS.ENDED]: {
    label: "Đã kết thúc",
    className: "bg-gray-100 text-gray-800 dark:bg-gray-800 dark:text-gray-200",
  },
  [CONTRACT_STATUS.CANCELLED]: {
    label: "Đã hủy",
    className: "bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200",
  },
};

interface SignatureStatusProps {
  status: number;
}

export function SignatureStatus({ status }: SignatureStatusProps) {
  const config = statusConfig[status];
  if (!config) return <Badge variant="outline">Không xác định</Badge>;
  return (
    <Badge className={cn("font-medium border-0", config.className)}>
      {config.label}
    </Badge>
  );
}
