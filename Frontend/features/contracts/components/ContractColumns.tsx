"use client";

import { Pencil, Trash2, MoreHorizontal, RefreshCw, XCircle, Ban, PenTool } from "lucide-react";

import type { ContractResponse } from "@/features/contracts/types";
import type { Column } from "@/components/shared/DataTable";
import { SignatureStatus } from "./SignatureStatus";
import { formatCurrency, formatDate } from "@/lib/utils";

import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";

// Status constants
const STATUS_DRAFT = 0;
const STATUS_ACTIVE = 2;

// ─── Props ────────────────────────────────────────────────────────────────────

interface ContractColumnCallbacks {
  onEdit: (contract: ContractResponse) => void;
  onDelete: (contract: ContractResponse) => void;
  onRenew: (contract: ContractResponse) => void;
  onTerminate: (contract: ContractResponse) => void;
  onCancel: (contract: ContractResponse) => void;
  onSign: (contract: ContractResponse) => void;
  hasLandlordSignature?: boolean;
}

// ─── Column factory ───────────────────────────────────────────────────────────

export function getContractColumns(
  callbacks: ContractColumnCallbacks
): Column<ContractResponse>[] {
  return [
    {
      key: "contract_id",
      header: "ID",
      cell: (row) => (
        <span className="font-mono text-sm text-muted-foreground">
          #{row.contract_id}
        </span>
      ),
    },
    {
      key: "customer_id",
      header: "Khách thuê",
      cell: (row) => (
        <span className="font-medium">
          {row.customer_name?.trim() || "Không xác định"}
        </span>
      ),
    },
    {
      key: "room_id",
      header: "Phòng",
      cell: (row) => (
        <span className="font-medium">
          {row.room_number?.trim() || "Không xác định"}
        </span>
      ),
    },
    {
      key: "start_date",
      header: "Ngày bắt đầu",
      cell: (row) => (
        <span className="text-sm">{formatDate(row.start_date)}</span>
      ),
    },
    {
      key: "end_date",
      header: "Ngày kết thúc",
      cell: (row) => (
        <span className="text-sm">{formatDate(row.end_date)}</span>
      ),
    },
    {
      key: "deposit",
      header: "Tiền cọc",
      cell: (row) => (
        <span className="tabular-nums">{formatCurrency(row.deposit)}</span>
      ),
    },
    {
      key: "status",
      header: "Trạng thái",
      cell: (row) => <SignatureStatus status={row.status} />,
    },
    {
      key: "actions",
      header: "Hành động",
      className: "text-right w-[120px]",
      cell: (row) => {
        const canSign = row.status === STATUS_DRAFT;
        const canManage = row.status === STATUS_ACTIVE;

        return (
          <div className="flex items-center justify-end gap-1">
            {canSign && (
              <Button
                variant="ghost"
                size="icon"
                className="rounded-xl h-8 w-8 text-blue-600 hover:text-blue-700"
                onClick={() => callbacks.onSign(row)}
                title={
                  row.status === STATUS_DRAFT && callbacks.hasLandlordSignature
                    ? "Ký tự động"
                    : "Ký hợp đồng"
                }
              >
                <PenTool className="h-4 w-4" />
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
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button
                  variant="ghost"
                  size="icon"
                  className="rounded-xl h-8 w-8"
                  title="Thêm hành động"
                >
                  <MoreHorizontal className="h-4 w-4" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end">
                <DropdownMenuLabel>Hành động hợp đồng</DropdownMenuLabel>
                <DropdownMenuSeparator />
                <DropdownMenuItem
                  onClick={() => callbacks.onRenew(row)}
                  disabled={!canManage}
                >
                  <RefreshCw className="mr-2 h-4 w-4" />
                  Gia hạn
                </DropdownMenuItem>
                <DropdownMenuItem
                  onClick={() => callbacks.onTerminate(row)}
                  disabled={!canManage}
                  className="text-orange-600 focus:text-orange-600"
                >
                  <XCircle className="mr-2 h-4 w-4" />
                  Kết thúc
                </DropdownMenuItem>
                <DropdownMenuSeparator />
                <DropdownMenuItem
                  onClick={() => callbacks.onCancel(row)}
                  disabled={row.status >= STATUS_ACTIVE}
                  className="text-destructive focus:text-destructive"
                >
                  <Ban className="mr-2 h-4 w-4" />
                  Hủy hợp đồng
                </DropdownMenuItem>
                <DropdownMenuItem
                  onClick={() => callbacks.onDelete(row)}
                  disabled={row.status === STATUS_ACTIVE}
                  className="text-destructive focus:text-destructive"
                >
                  <Trash2 className="mr-2 h-4 w-4" />
                  Xóa
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        );
      },
    },
  ];
}
