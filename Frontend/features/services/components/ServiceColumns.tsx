"use client";

import { Pencil, Trash2 } from "lucide-react";

import type { ServiceResponse } from "@/features/services/types";
import { formatCurrency } from "@/lib/utils";
import { Column } from "@/components/shared/DataTable";
import { Button } from "@/components/ui/button";

// ─── Column factory ─────────────────────────────────────────────────────────────

interface ServiceColumnCallbacks {
  onEdit: (service: ServiceResponse) => void;
  onDelete: (service: ServiceResponse) => void;
}

export function getServiceColumns({
  onEdit,
  onDelete,
}: ServiceColumnCallbacks): Column<ServiceResponse>[] {
  return [
    {
      key: "service_name",
      header: "Tên dịch vụ",
      cell: (row) => <span className="font-medium">{row.service_name}</span>,
    },
    {
      key: "unit_price",
      header: "Đơn giá",
      cell: (row) => (
        <span className="tabular-nums">{formatCurrency(row.unit_price)}</span>
      ),
    },
    {
      key: "unit",
      header: "Đơn vị",
      cell: (row) =>
        row.unit ? (
          <span className="text-sm">{row.unit}</span>
        ) : (
          <span className="text-muted-foreground">—</span>
        ),
    },
    {
      key: "description",
      header: "Mô tả",
      cell: (row) =>
        row.description ? (
          <span
            className="max-w-[240px] truncate block text-sm text-muted-foreground"
            title={row.description}
          >
            {row.description}
          </span>
        ) : (
          <span className="text-muted-foreground">—</span>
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
