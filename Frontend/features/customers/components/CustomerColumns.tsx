"use client";

import Link from "next/link";
import { FileDown, FilePlus, FileSignature, Pencil, Trash2, User } from "lucide-react";
import { toast } from "sonner";

import type { CustomerResponse } from "@/features/customers/types";
import type { Column } from "@/components/shared/DataTable";
import { api } from "@/lib/api";
import { formatDate } from "@/lib/utils";
import { Button } from "@/components/ui/button";

async function downloadCt01Pdf(declarationId: number) {
  try {
    const res = await api.get(`/residence/declarations/${declarationId}/ct01.pdf`, {
      responseType: "blob",
    });
    const blob = new Blob([res.data as Blob], { type: "application/pdf" });
    const url = URL.createObjectURL(blob);
    window.open(url, "_blank", "noopener");
    setTimeout(() => URL.revokeObjectURL(url), 60_000);
  } catch (err) {
    const msg = err instanceof Error ? err.message : "Không tải được file PDF";
    toast.error(msg);
  }
}

// ─── CT01 cross-reference ─────────────────────────────────────────────────────
// CT01 state now comes pre-computed from the backend via `customer.ct01_state`
// (see GetCustomersWithCt01Handler). The column is a pure renderer.

interface CustomerColumnCallbacks {
  onEdit: (customer: CustomerResponse) => void;
  onDelete: (customer: CustomerResponse) => void;
  onCreateCt01?: (
    customer: CustomerResponse,
    ctx: { roomId: number; contractId: number }
  ) => void;
  isCreatingCt01?: boolean;
}

export function getCustomerColumns({
  onEdit,
  onDelete,
  onCreateCt01,
  isCreatingCt01,
}: CustomerColumnCallbacks): Column<CustomerResponse>[] {
  return [
    {
      key: "full_name",
      header: "Họ tên",
      cell: (row) => (
        <div className="flex items-center gap-2">
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-muted">
            <User className="h-4 w-4 text-muted-foreground" />
          </div>
          <span className="font-medium">{row.full_name}</span>
        </div>
      ),
    },
    {
      key: "phone",
      header: "Điện thoại",
      cell: (row) =>
        row.phone ? (
          <span>{row.phone}</span>
        ) : (
          <span className="text-muted-foreground">—</span>
        ),
    },
    {
      key: "cccd",
      header: "CCCD",
      cell: (row) =>
        row.cccd ? (
          <span className="font-mono text-sm">{row.cccd}</span>
        ) : (
          <span className="text-muted-foreground">—</span>
        ),
    },
    {
      key: "email",
      header: "Email",
      cell: (row) =>
        row.email ? (
          <span className="text-sm">{row.email}</span>
        ) : (
          <span className="text-muted-foreground">—</span>
        ),
    },
    {
      key: "address",
      header: "Địa chỉ",
      cell: (row) =>
        row.address ? (
          <span
            className="max-w-[180px] truncate block text-sm"
            title={row.address}
          >
            {row.address}
          </span>
        ) : (
          <span className="text-muted-foreground">—</span>
        ),
    },
    {
      key: "ct01",
      header: "Tạm trú CT01",
      cell: (row) => {
        const state = row.ct01_state;
        if (!state) {
          return <span className="text-muted-foreground">—</span>;
        }
        switch (state.kind) {
          case "no-contract":
            return <span className="text-muted-foreground">—</span>;
          case "ready-to-create":
            if (state.room_id == null || state.contract_id == null) {
              return <span className="text-muted-foreground">—</span>;
            }
            return (
              <Button
                size="sm"
                variant="outline"
                className="h-8 rounded-lg"
                disabled={isCreatingCt01}
                onClick={() => onCreateCt01?.(row, {
                  roomId: state.room_id!,
                  contractId: state.contract_id!,
                })}
              >
                <FilePlus className="mr-1.5 h-3.5 w-3.5" />
                Tạo tờ khai
              </Button>
            );
          case "draft":
            if (state.declaration_id == null) return null;
            return (
              <Link href={`/residence/${state.declaration_id}`}>
                <Button
                  size="sm"
                  variant="secondary"
                  className="h-8 rounded-lg"
                >
                  <FileSignature className="mr-1.5 h-3.5 w-3.5" />
                  Bản nháp
                </Button>
              </Link>
            );
          case "submitted":
            if (state.declaration_id == null) return null;
            return (
              <div className="flex items-center gap-1">
                {state.pdf_ready && (
                  <Button
                    size="sm"
                    variant="outline"
                    className="h-8 rounded-lg"
                    title="Tải PDF CT01"
                    onClick={() => downloadCt01Pdf(state.declaration_id!)}
                  >
                    <FileDown className="mr-1.5 h-3.5 w-3.5" />
                    PDF
                  </Button>
                )}
                <Link href={`/residence/${state.declaration_id}`}>
                  <Button
                    size="sm"
                    variant="ghost"
                    className="h-8 rounded-lg"
                  >
                    Xem
                  </Button>
                </Link>
              </div>
            );
        }
      },
    },
    {
      key: "created_date",
      header: "Ngày tạo",
      cell: (row) => (
        <span className="text-sm text-muted-foreground">
          {formatDate(row.created_date)}
        </span>
      ),
    },
    {
      key: "actions",
      header: "Hành động",
      className: "text-right w-[100px]",
      cell: (row) => (
        <div className="flex items-center justify-end gap-1">
          <Button
            variant="ghost"
            size="icon"
            className="rounded-xl h-8 w-8"
            onClick={() => onEdit(row)}
            title="Chỉnh sửa"
          >
            <Pencil className="h-4 w-4" />
          </Button>
          <Button
            variant="ghost"
            size="icon"
            className="rounded-xl h-8 w-8 text-destructive hover:text-destructive"
            onClick={() => onDelete(row)}
            title="Xóa"
          >
            <Trash2 className="h-4 w-4" />
          </Button>
        </div>
      ),
    },
  ];
}
