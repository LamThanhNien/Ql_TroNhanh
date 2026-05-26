"use client";

import { Pencil, Lock, Unlock, UserCheck } from "lucide-react";

import type { AccountResponse } from "@/features/accounts/types";
import type { Column } from "@/components/shared/DataTable";
import { StatusBadge } from "@/components/shared/StatusBadge";
import { formatDate, getRoleName } from "@/lib/utils";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Switch } from "@/components/ui/switch";

const roleBadgeClass: Record<number, string> = {
  0: "bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-200",
  1: "bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200",
  2: "bg-sky-100 text-sky-800 dark:bg-sky-900 dark:text-sky-200",
};

interface AccountColumnCallbacks {
  onEdit: (account: AccountResponse) => void;
  onToggleStatus: (account: AccountResponse) => void;
  onToggleIot: (account: AccountResponse) => void;
  isStatusPending: boolean;
  isIotPending: boolean;
  currentUserId?: number;
  isAdmin?: boolean;
  onImpersonate?: (account: AccountResponse) => void;
  isImpersonatePending?: boolean;
}

export function getAccountColumns(
  callbacks: AccountColumnCallbacks
): Column<AccountResponse>[] {
  return [
    {
      key: "username",
      header: "Tên đăng nhập",
      cell: (row) => <span className="font-medium">{row.username}</span>,
    },
    {
      key: "full_name",
      header: "Họ tên",
      cell: (row) => row.full_name,
    },
    {
      key: "role",
      header: "Vai trò",
      cell: (row) => (
        <Badge
          className={`font-medium border-0 ${roleBadgeClass[row.role] ?? ""}`}
        >
          {getRoleName(row.role)}
        </Badge>
      ),
    },
    {
      key: "status",
      header: "Trạng thái",
      cell: (row) => <StatusBadge type="account" status={row.status} />,
    },
    {
      key: "iot",
      header: "IOT",
      cell: (row) => {
        if (row.role !== 1) {
          return <span className="text-muted-foreground">—</span>;
        }
        return (
          <Switch
            checked={row.iot_enabled === 1}
            disabled={callbacks.isIotPending}
            onCheckedChange={() => callbacks.onToggleIot(row)}
            aria-label="Bật/tắt IoT cho chủ trọ"
          />
        );
      },
    },
    {
      key: "created_date",
      header: "Ngày tạo",
      cell: (row) => formatDate(row.created_date),
    },
    {
      key: "actions",
      header: "Hành động",
      className: "text-right w-[220px]",
      cell: (row) => {
        const isLandlordRow = row.role === 1;
        const showAdminLandlordActions = callbacks.isAdmin && isLandlordRow;
        return (
          <div className="flex items-center justify-end gap-1">
            {showAdminLandlordActions && (
              <Button
                variant="ghost"
                size="icon"
                className="rounded-xl h-8 w-8 text-amber-600 hover:text-amber-600"
                onClick={() => callbacks.onImpersonate?.(row)}
                disabled={
                  callbacks.isImpersonatePending || row.status !== 1
                }
                title={
                  row.status !== 1
                    ? "Tài khoản bị khoá — không thể hỗ trợ"
                    : "Vào chế độ hỗ trợ chủ trọ"
                }
              >
                <UserCheck className="h-4 w-4" />
              </Button>
            )}
            <Button
              variant="ghost"
              size="icon"
              className="rounded-xl h-8 w-8"
              onClick={() => callbacks.onEdit(row)}
              title="Chỉnh sửa"
            >
              <Pencil className="h-4 w-4" />
            </Button>
            <Button
              variant="ghost"
              size="icon"
              className={`h-8 w-8 rounded-xl ${
                row.status === 1
                  ? "text-destructive hover:text-destructive"
                  : "text-green-600 hover:text-green-600"
              }`}
              onClick={() => callbacks.onToggleStatus(row)}
              disabled={callbacks.isStatusPending || row.account_id === callbacks.currentUserId}
              title={row.account_id === callbacks.currentUserId ? "Không thể tự khóa tài khoản của chính mình" : row.status === 1 ? "Khóa tài khoản" : "Mở khóa tài khoản"}>
              {row.status === 1 ? (
                <Lock className="h-4 w-4" />
              ) : (
                <Unlock className="h-4 w-4" />
              )}
            </Button>
          </div>
        );
      },
    },
  ];
}
