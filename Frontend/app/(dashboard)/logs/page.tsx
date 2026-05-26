"use client";

import { useState } from "react";
import Link from "next/link";
import { Terminal, X } from "lucide-react";
import { useLogs } from "@/features/logs/hooks";
import {
  formatLogAction,
  formatLogActor,
  formatLogTargetType,
  logActionColor,
  logTargetHref,
} from "@/features/logs/utils";
import { PageHeader } from "@/components/shared/PageHeader";
import { DataTable } from "@/components/shared/DataTable";
import type { ActivityLogResponse } from "@/features/logs/types";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { formatDateTime } from "@/lib/utils";

const TARGET_TYPE_OPTIONS: Array<{ value: string; label: string }> = [
  { value: "contract", label: "Hợp đồng" },
  { value: "bill", label: "Hóa đơn" },
  { value: "payment", label: "Thanh toán" },
  { value: "account", label: "Tài khoản" },
  { value: "customer", label: "Khách thuê" },
  { value: "room", label: "Phòng" },
  { value: "service", label: "Dịch vụ" },
  { value: "utility_reading", label: "Chỉ số điện nước" },
  { value: "request", label: "Yêu cầu" },
  { value: "notification", label: "Thông báo" },
  { value: "iot_device_map", label: "Thiết bị IoT" },
  { value: "config", label: "Cấu hình" },
  { value: "landlord_profile", label: "Hồ sơ chủ trọ" },
  { value: "residence_declaration", label: "Tờ khai cư trú" },
];

const TARGET_ALL = "_ALL_";

function ActionBadge({ action }: { action: string }) {
  const cls = logActionColor(action);
  return (
    <span
      className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium ${cls}`}
      title={action}
    >
      {formatLogAction(action)}
    </span>
  );
}

function TargetCell({ row }: { row: ActivityLogResponse }) {
  if (!row.target_type) return <span>—</span>;
  const label = `${formatLogTargetType(row.target_type)}${row.target_id ? ` #${row.target_id}` : ""}`;
  const href = logTargetHref(row.target_type, row.target_id);
  if (href) {
    return (
      <Link
        href={href}
        className="text-primary underline-offset-2 hover:underline"
      >
        {label}
      </Link>
    );
  }
  return <span>{label}</span>;
}

const columns = [
  {
    key: "created_date",
    header: "Thời gian",
    cell: (row: ActivityLogResponse) =>
      row.created_date ? formatDateTime(row.created_date) : "—",
  },
  {
    key: "username",
    header: "Người dùng",
    cell: (row: ActivityLogResponse) => formatLogActor(row.username),
  },
  {
    key: "action",
    header: "Hành động",
    cell: (row: ActivityLogResponse) => <ActionBadge action={row.action} />,
  },
  {
    key: "target_type",
    header: "Đối tượng",
    cell: (row: ActivityLogResponse) => <TargetCell row={row} />,
  },
  {
    key: "description",
    header: "Mô tả",
    cell: (row: ActivityLogResponse) => (
      <span className="text-sm text-muted-foreground">
        {row.description ?? "—"}
      </span>
    ),
  },
  {
    key: "ip_address",
    header: "IP",
    cell: (row: ActivityLogResponse) => (
      <span className="font-mono text-xs">{row.ip_address ?? "—"}</span>
    ),
  },
];

export default function LogsPage() {
  const [page, setPage] = useState(1);
  const [actionSearch, setActionSearch] = useState("");
  const [usernameSearch, setUsernameSearch] = useState("");
  const [targetType, setTargetType] = useState<string>(TARGET_ALL);
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");

  const filters: Record<string, unknown> = { page, page_size: 20 };
  if (actionSearch.trim()) filters.action = actionSearch.trim().toUpperCase();
  if (usernameSearch.trim()) filters.username = usernameSearch.trim();
  if (targetType !== TARGET_ALL) filters.target_type = targetType;
  if (dateFrom) filters.date_from = dateFrom;
  if (dateTo) filters.date_to = dateTo;

  const { data, isLoading } = useLogs(filters);
  const logs = data?.items ?? [];
  const pagination = data?.pagination ?? null;

  const hasFilters =
    actionSearch || usernameSearch || targetType !== TARGET_ALL || dateFrom || dateTo;

  const reset = () => {
    setActionSearch("");
    setUsernameSearch("");
    setTargetType(TARGET_ALL);
    setDateFrom("");
    setDateTo("");
    setPage(1);
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <PageHeader
        title="Nhật ký hệ thống"
        description="Lịch sử hoạt động trong hệ thống"
      />

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3 items-end">
        <div className="lg:col-span-1 flex items-center gap-2 text-muted-foreground">
          <Terminal className="h-4 w-4" />
          <span className="text-sm">Bộ lọc</span>
        </div>
        <Input
          aria-label="Tìm theo mã hành động"
          placeholder="Mã hành động (VD: SIGN_CONTRACT)"
          value={actionSearch}
          onChange={(e) => {
            setActionSearch(e.target.value);
            setPage(1);
          }}
          className="rounded-xl h-11"
        />
        <Input
          aria-label="Tìm theo username"
          placeholder="Username..."
          value={usernameSearch}
          onChange={(e) => {
            setUsernameSearch(e.target.value);
            setPage(1);
          }}
          className="rounded-xl h-11"
        />
        <Select
          value={targetType}
          onValueChange={(v) => {
            setTargetType(v);
            setPage(1);
          }}
        >
          <SelectTrigger
            aria-label="Lọc theo loại đối tượng"
            className="rounded-xl h-11"
          >
            <SelectValue placeholder="Loại đối tượng" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={TARGET_ALL}>Tất cả đối tượng</SelectItem>
            {TARGET_TYPE_OPTIONS.map((o) => (
              <SelectItem key={o.value} value={o.value}>
                {o.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Input
          aria-label="Từ ngày"
          type="date"
          value={dateFrom}
          onChange={(e) => {
            setDateFrom(e.target.value);
            setPage(1);
          }}
          className="rounded-xl h-11"
        />
        <Input
          aria-label="Đến ngày"
          type="date"
          value={dateTo}
          onChange={(e) => {
            setDateTo(e.target.value);
            setPage(1);
          }}
          className="rounded-xl h-11"
        />
      </div>

      {hasFilters && (
        <div>
          <Button
            variant="outline"
            size="sm"
            onClick={reset}
            className="gap-1"
          >
            <X className="h-4 w-4" /> Xóa bộ lọc
          </Button>
        </div>
      )}

      <DataTable<ActivityLogResponse>
        columns={columns}
        data={logs}
        loading={isLoading}
        pagination={pagination}
        onPageChange={setPage}
        keyExtractor={(r) => r.log_id}
        emptyMessage="Chưa có nhật ký hoạt động nào"
      />
    </div>
  );
}
