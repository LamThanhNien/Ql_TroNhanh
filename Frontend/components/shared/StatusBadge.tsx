import {
  CheckCircle,
  XCircle,
  Clock,
  AlertTriangle,
  Wrench,
  Home,
  FileText,
  Ban,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

interface StatusBadgeProps {
  status: number;
  type: "room" | "contract" | "request" | "payment" | "account" | "bill";
}

interface StatusConfig {
  label: string;
  className: string;
  icon: React.ElementType;
}

const configs: Record<
  StatusBadgeProps["type"],
  Record<number, StatusConfig>
> = {
  room: {
    0: {
      label: "Trống",
      className: "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/50 dark:text-emerald-300",
      icon: Home,
    },
    1: {
      label: "Đang thuê",
      className: "bg-blue-100 text-blue-800 dark:bg-blue-900/50 dark:text-blue-300",
      icon: CheckCircle,
    },
    2: {
      label: "Đang sửa",
      className: "bg-amber-100 text-amber-800 dark:bg-amber-900/50 dark:text-amber-300",
      icon: Wrench,
    },
  },
  contract: {
    0: {
      label: "Bản nháp",
      className: "bg-slate-100 text-slate-700 dark:bg-slate-800/50 dark:text-slate-300",
      icon: FileText,
    },
    1: {
      label: "Chủ trọ đã ký",
      className: "bg-amber-100 text-amber-800 dark:bg-amber-900/50 dark:text-amber-300",
      icon: Clock,
    },
    2: {
      label: "Hiệu lực",
      className: "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/50 dark:text-emerald-300",
      icon: CheckCircle,
    },
    3: {
      label: "Đã kết thúc",
      className: "bg-gray-100 text-gray-700 dark:bg-gray-800/50 dark:text-gray-300",
      icon: XCircle,
    },
    4: {
      label: "Đã hủy",
      className: "bg-red-100 text-red-800 dark:bg-red-900/50 dark:text-red-300",
      icon: Ban,
    },
  },
  request: {
    0: {
      label: "Chờ xử lý",
      className: "bg-amber-100 text-amber-800 dark:bg-amber-900/50 dark:text-amber-300",
      icon: Clock,
    },
    1: {
      label: "Đang xử lý",
      className: "bg-blue-100 text-blue-800 dark:bg-blue-900/50 dark:text-blue-300",
      icon: Wrench,
    },
    2: {
      label: "Hoàn thành",
      className: "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/50 dark:text-emerald-300",
      icon: CheckCircle,
    },
    3: {
      label: "Từ chối",
      className: "bg-red-100 text-red-800 dark:bg-red-900/50 dark:text-red-300",
      icon: XCircle,
    },
  },
  payment: {
    0: {
      label: "Chờ xác nhận",
      className: "bg-amber-100 text-amber-800 dark:bg-amber-900/50 dark:text-amber-300",
      icon: Clock,
    },
    1: {
      label: "Đã xác nhận",
      className: "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/50 dark:text-emerald-300",
      icon: CheckCircle,
    },
    2: {
      label: "Đã hủy",
      className: "bg-red-100 text-red-800 dark:bg-red-900/50 dark:text-red-300",
      icon: Ban,
    },
  },
  account: {
    0: {
      label: "Đã khóa",
      className: "bg-red-100 text-red-800 dark:bg-red-900/50 dark:text-red-300",
      icon: Ban,
    },
    1: {
      label: "Hoạt động",
      className: "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/50 dark:text-emerald-300",
      icon: CheckCircle,
    },
  },
  bill: {
    0: {
      label: "Chưa thanh toán",
      className: "bg-red-100 text-red-800 dark:bg-red-900/50 dark:text-red-300",
      icon: AlertTriangle,
    },
    1: {
      label: "Đã thanh toán",
      className: "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/50 dark:text-emerald-300",
      icon: CheckCircle,
    },
  },
};

export function StatusBadge({ status, type }: StatusBadgeProps) {
  const config = configs[type]?.[status];
  if (!config) return <Badge variant="outline">Không xác định</Badge>;
  const Icon = config.icon;
  return (
    <Badge
      className={cn(
        "font-semibold border-0 rounded-full px-3 py-1 text-[13px] gap-1.5 inline-flex items-center",
        config.className
      )}
    >
      <Icon className="h-3.5 w-3.5" />
      {config.label}
    </Badge>
  );
}
