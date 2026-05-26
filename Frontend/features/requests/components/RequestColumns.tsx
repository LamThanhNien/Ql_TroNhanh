"use client";

import { Eye, Settings2 } from "lucide-react";

import type { RequestResponse } from "@/features/requests/types";
import { formatDate } from "@/lib/utils";
import { Column } from "@/components/shared/DataTable";
import { StatusBadge } from "@/components/shared/StatusBadge";
import { Button } from "@/components/ui/button";

// ─── Constants ──────────────────────────────────────────────────────────────────

const MAX_TRUNCATE = 60;

function truncate(text: string, max = MAX_TRUNCATE) {
  if (!text) return "—";
  return text.length > max ? text.slice(0, max) + "..." : text;
}

// ─── Column factory ─────────────────────────────────────────────────────────────

interface RequestColumnCallbacks {
  onView: (request: RequestResponse) => void;
  onUpdateStatus: (request: RequestResponse) => void;
}

export function getRequestColumns({
  onView,
  onUpdateStatus,
}: RequestColumnCallbacks): Column<RequestResponse>[] {
  return [
    {
      key: "request_id",
      header: "ID",
      cell: (row) => (
        <span className="font-mono text-sm text-muted-foreground">
          #{row.request_id}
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
        <span>{row.room_number?.trim() || "Không xác định"}</span>
      ),
    },
    {
      key: "content",
      header: "Nội dung",
      cell: (row) => (
        <span
          className="text-sm text-muted-foreground max-w-[200px] block"
          title={row.content}
        >
          {truncate(row.content)}
        </span>
      ),
    },
    {
      key: "status",
      header: "Trạng thái",
      cell: (row) => <StatusBadge type="request" status={row.status} />,
    },
    {
      key: "response",
      header: "Phản hồi",
      cell: (row) =>
        row.response ? (
          <span
            className="text-sm text-muted-foreground max-w-[160px] block"
            title={row.response}
          >
            {truncate(row.response, 40)}
          </span>
        ) : (
          <span className="text-muted-foreground">—</span>
        ),
    },
    {
      key: "created_date",
      header: "Ngày tạo",
      cell: (row) =>
        row.created_date ? (
          formatDate(row.created_date)
        ) : (
          <span className="text-muted-foreground">—</span>
        ),
    },
    {
      key: "actions",
      header: "Hành động",
      className: "text-right w-[120px]",
      cell: (row) => (
        <div className="flex items-center justify-end gap-1">
          <Button
            variant="ghost"
            size="icon"
            className="rounded-xl h-8 w-8"
            onClick={() => onView(row)}
            title="Xem chi tiết"
          >
            <Eye className="h-4 w-4" />
          </Button>
          <Button
            variant="ghost"
            size="icon"
            className="rounded-xl h-8 w-8"
            onClick={() => onUpdateStatus(row)}
            title="Cập nhật trạng thái"
          >
            <Settings2 className="h-4 w-4" />
          </Button>
        </div>
      ),
    },
  ];
}
