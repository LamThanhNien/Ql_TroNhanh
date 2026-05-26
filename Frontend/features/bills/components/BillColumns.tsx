"use client";

import {
  Eye,
  Bell,
  Trash2,
  FileDown,
  ShieldCheck,
  ShieldOff,
  FileSignature,
  Download,
} from "lucide-react";

import type { BillResponse } from "@/features/bills/types";
import type { Column } from "@/components/shared/DataTable";
import { StatusBadge } from "@/components/shared/StatusBadge";
import { Button } from "@/components/ui/button";
import { formatCurrency, formatDate } from "@/lib/utils";

interface BillColumnCallbacks {
  onViewDetail: (bill: BillResponse) => void;
  onSendNotification: (id: number) => void;
  onDelete: (bill: BillResponse) => void;
  onExport: (bill: BillResponse) => void;
  onSignInvoice: (bill: BillResponse) => void;
  onDownloadXml: (bill: BillResponse) => void;
  isSendingNotification?: boolean;
  isSigning?: boolean;
}

function SignatureBadge({ status }: { status?: number }) {
  if (status === 1) {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2 py-0.5 text-xs font-medium text-emerald-800 dark:bg-emerald-900/30 dark:text-emerald-300">
        <ShieldCheck className="h-3 w-3" />
        Đã ký số
      </span>
    );
  }
  if (status === 2) {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2 py-0.5 text-xs font-medium text-amber-800 dark:bg-amber-900/30 dark:text-amber-300">
        <ShieldOff className="h-3 w-3" />
        Đã hủy ký
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 rounded-full bg-muted px-2 py-0.5 text-xs font-medium text-muted-foreground">
      Chưa ký
    </span>
  );
}

export function getBillColumns({
  onViewDetail,
  onSendNotification,
  onDelete,
  onExport,
  onSignInvoice,
  onDownloadXml,
  isSendingNotification,
  isSigning,
}: BillColumnCallbacks): Column<BillResponse>[] {
  return [
    {
      key: "bill_id",
      header: "ID",
      cell: (row) => (
        <span className="font-mono text-sm text-muted-foreground">#{row.bill_id}</span>
      ),
    },
    {
      key: "contract_id",
      header: "Hợp đồng",
      cell: (row) => <span className="font-medium">HĐ #{row.contract_id}</span>,
    },
    {
      key: "month_year",
      header: "Tháng/Năm",
      cell: (row) => (
        <span>
          {String(row.month).padStart(2, "0")}/{row.year}
        </span>
      ),
    },
    {
      key: "total_amount",
      header: "Tổng tiền",
      cell: (row) => <span className="font-medium">{formatCurrency(row.total_amount)}</span>,
    },
    {
      key: "due_date",
      header: "Hạn thanh toán",
      cell: (row) =>
        row.due_date ? (
          formatDate(row.due_date)
        ) : (
          <span className="text-muted-foreground">&mdash;</span>
        ),
    },
    {
      key: "paid",
      header: "Trạng thái",
      cell: (row) => <StatusBadge type="bill" status={row.paid} />,
    },
    {
      key: "signature_status",
      header: "Chữ ký số",
      cell: (row) => (
        <div className="flex flex-col gap-0.5">
          <SignatureBadge status={row.signature_status} />
          {row.invoice_no && row.invoice_symbol && (
            <span className="font-mono text-xs text-muted-foreground">
              {row.invoice_symbol}/{row.invoice_no}
            </span>
          )}
        </div>
      ),
    },
    {
      key: "actions",
      header: "Hành động",
      className: "text-right w-[260px]",
      cell: (row) => {
        const signed = row.signature_status === 1;
        return (
          <div className="flex items-center justify-end gap-1">
            <Button
              variant="ghost"
              size="icon"
              className="rounded-xl h-8 w-8"
              onClick={() => onViewDetail(row)}
              title="Xem chi tiết"
            >
              <Eye className="h-4 w-4" />
            </Button>
            <Button
              variant="ghost"
              size="icon"
              className="rounded-xl h-8 w-8"
              onClick={() => onExport(row)}
              title="Xuất hóa đơn PDF"
            >
              <FileDown className="h-4 w-4" />
            </Button>
            {signed ? (
              <Button
                variant="ghost"
                size="icon"
                className="rounded-xl h-8 w-8"
                onClick={() => onDownloadXml(row)}
                title="Tải XML đã ký"
              >
                <Download className="h-4 w-4" />
              </Button>
            ) : (
              <Button
                variant="ghost"
                size="icon"
                className="rounded-xl h-8 w-8 text-emerald-600 hover:text-emerald-700"
                onClick={() => onSignInvoice(row)}
                disabled={isSigning}
                title="Ký số hóa đơn"
              >
                <FileSignature className="h-4 w-4" />
              </Button>
            )}
            <Button
              variant="ghost"
              size="icon"
              className="rounded-xl h-8 w-8"
              onClick={() => onSendNotification(row.bill_id)}
              disabled={isSendingNotification}
              title="Gửi thông báo"
            >
              <Bell className="h-4 w-4" />
            </Button>
            <Button
              variant="ghost"
              size="icon"
              className="rounded-xl h-8 w-8 text-destructive hover:text-destructive"
              onClick={() => onDelete(row)}
              title="Xóa"
              disabled={signed}
            >
              <Trash2 className="h-4 w-4" />
            </Button>
          </div>
        );
      },
    },
  ];
}
