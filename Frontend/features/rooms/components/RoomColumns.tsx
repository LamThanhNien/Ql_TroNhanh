"use client";

import Image from "next/image";
import { MoreHorizontal, Pencil, Trash2 } from "lucide-react";

import type { RoomResponse } from "@/features/rooms/types";
import { formatCurrency } from "@/lib/utils";
import type { Column } from "@/components/shared/DataTable";
import { StatusBadge } from "@/components/shared/StatusBadge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";

const ROOM_STATUS_LABELS: Record<number, string> = {
  0: "Trống",
  1: "Đang thuê",
  2: "Đang sửa",
};

interface RoomColumnCallbacks {
  onEdit: (room: RoomResponse) => void;
  onDelete: (room: RoomResponse) => void;
  onStatusChange: (room: RoomResponse, status: number) => void;
  isStatusChangePending?: boolean;
}

export function getRoomColumns({
  onEdit,
  onDelete,
  onStatusChange,
  isStatusChangePending = false,
}: RoomColumnCallbacks): Column<RoomResponse>[] {
  return [
    {
      key: "primary_image_url",
      header: "Ảnh",
      cell: (row) =>
        row.primary_image_url ? (
          <div className="h-12 w-16 overflow-hidden rounded-md border bg-muted">
            <Image
              src={row.primary_image_url}
              alt={row.room_number}
              width={160}
              height={120}
              className="h-full w-full object-cover"
            />
          </div>
        ) : (
          <div className="flex h-12 w-16 items-center justify-center rounded-md border border-dashed text-xs text-muted-foreground">
            Chưa có
          </div>
        ),
    },
    {
      key: "room_number",
      header: "Số phòng",
      cell: (row) => <span className="font-medium">{row.room_number}</span>,
    },
    {
      key: "price",
      header: "Giá",
      cell: (row) => formatCurrency(row.price),
    },
    {
      key: "area",
      header: "Diện tích (m²)",
      cell: (row) =>
        row.area != null ? <span>{row.area} m²</span> : <span className="text-muted-foreground">—</span>,
    },
    {
      key: "status",
      header: "Trạng thái",
      cell: (row) => <StatusBadge type="room" status={row.status} />,
    },
    {
      key: "current_tenant_name",
      header: "Người thuê hiện tại",
      cell: (row) => {
        if (row.status !== 1) {
          return <span className="text-muted-foreground">—</span>;
        }
        return row.current_tenant_name ? (
          <span className="font-medium">{row.current_tenant_name}</span>
        ) : (
          <span className="text-amber-600">Chưa có hợp đồng hiệu lực</span>
        );
      },
    },
    {
      key: "has_unpaid_rent",
      header: "Nợ tiền phòng",
      cell: (row) => {
        if (row.status !== 1) {
          return <span className="text-muted-foreground">Không áp dụng</span>;
        }

        if (row.has_unpaid_rent) {
          return (
            <div className="space-y-1">
              <Badge variant="destructive">Đang nợ</Badge>
              {row.unpaid_rent_amount ? (
                <p className="text-xs font-medium text-destructive">
                  {formatCurrency(row.unpaid_rent_amount)}
                </p>
              ) : null}
            </div>
          );
        }

        return <Badge className="bg-emerald-600 hover:bg-emerald-600">Không nợ</Badge>;
      },
    },
    {
      key: "actions",
      header: "Hành động",
      className: "w-[120px] text-right",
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
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button
                variant="ghost"
                size="icon"
                className="rounded-xl h-8 w-8"
                title="Đổi trạng thái"
              >
                <MoreHorizontal className="h-4 w-4" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              <DropdownMenuLabel>Đổi trạng thái</DropdownMenuLabel>
              <DropdownMenuSeparator />
              {([0, 1, 2] as const).map((status) => (
                <DropdownMenuItem
                  key={status}
                  disabled={row.status === status || isStatusChangePending}
                  onClick={() => onStatusChange(row, status)}
                  className={row.status === status ? "font-semibold" : ""}
                >
                  {ROOM_STATUS_LABELS[status]}
                  {row.status === status ? (
                    <span className="ml-auto text-xs text-muted-foreground">Hiện tại</span>
                  ) : null}
                </DropdownMenuItem>
              ))}
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      ),
    },
  ];
}
