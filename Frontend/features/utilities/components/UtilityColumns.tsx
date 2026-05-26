"use client";

import { Pencil, Trash2 } from "lucide-react";

import type { SoDienNuocResponse } from "@/features/utilities/types";
import { Column } from "@/components/shared/DataTable";
import { Button } from "@/components/ui/button";

// ─── Column factory ─────────────────────────────────────────────────────────────

interface UtilityColumnCallbacks {
  onEdit: (entry: SoDienNuocResponse) => void;
  onDelete: (entry: SoDienNuocResponse) => void;
  getRoomNumber: (roomId: number) => string;
  canDelete?: boolean;
}

export function getUtilityColumns({
  onEdit,
  onDelete,
  getRoomNumber,
  canDelete = true,
}: UtilityColumnCallbacks): Column<SoDienNuocResponse>[] {
  return [
    {
      key: "room_id",
      header: "Phòng",
      cell: (row) => (
        <span className="font-medium">{getRoomNumber(row.room_id)}</span>
      ),
    },
    {
      key: "month",
      header: "Tháng/Năm",
      cell: (row) => (
        <span className="text-sm tabular-nums">
          {row.month}/{row.year}
        </span>
      ),
    },
    {
      key: "electric",
      header: "Điện đầu/cuối",
      cell: (row) => (
        <span className="text-sm tabular-nums">
          {row.electric_start ?? "—"} / {row.electric_end ?? "—"}
        </span>
      ),
    },
    {
      key: "electric_usage",
      header: "Điện dùng (kWh)",
      cell: (row) =>
        row.electric_usage != null ? (
          <span className="tabular-nums font-medium">
            {row.electric_usage} kWh
          </span>
        ) : (
          <span className="text-muted-foreground">—</span>
        ),
    },
    {
      key: "water",
      header: "Nước đầu/cuối",
      cell: (row) => (
        <span className="text-sm tabular-nums">
          {row.water_start ?? "—"} / {row.water_end ?? "—"}
        </span>
      ),
    },
    {
      key: "water_usage",
      header: "Nước dùng (m³)",
      cell: (row) =>
        row.water_usage != null ? (
          <span className="tabular-nums font-medium">
            {row.water_usage} m³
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
          {canDelete && (
            <Button
              variant="ghost"
              size="icon"
              className="rounded-xl h-8 w-8 text-destructive hover:text-destructive"
              onClick={() => onDelete(row)}
              title="Xóa"
            >
              <Trash2 className="h-4 w-4" />
            </Button>
          )}
        </div>
      ),
    },
  ];
}
