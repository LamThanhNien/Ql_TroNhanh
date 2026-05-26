"use client";

import { CheckCircle, XCircle } from "lucide-react";

import type { PaymentResponse } from "@/features/payments/types";
import type { Column } from "@/components/shared/DataTable";
import { StatusBadge } from "@/components/shared/StatusBadge";
import { Button } from "@/components/ui/button";
import { formatCurrency, formatDate } from "@/lib/utils";

interface PaymentColumnCallbacks {
  onConfirm: (id: number) => void;
  onCancel: (id: number) => void;
  isConfirming?: boolean;
  isCancelling?: boolean;
}

export function getPaymentColumns({
  onConfirm,
  onCancel,
  isConfirming,
  isCancelling,
}: PaymentColumnCallbacks): Column<PaymentResponse>[] {
  return [
    {
      key: "payment_id",
      header: "ID",
      cell: (row) => (
        <span className="font-mono text-sm text-muted-foreground">
          #{row.payment_id}
        </span>
      ),
    },
    {
      key: "bill_id",
      header: "Hóa đơn",
      cell: (row) => (
        <span className="font-medium">HĐ #{row.bill_id}</span>
      ),
    },
    {
      key: "amount_paid",
      header: "Số tiền",
      cell: (row) => (
        <span className="font-medium">{formatCurrency(row.amount_paid)}</span>
      ),
    },
    {
      key: "payment_method",
      header: "Phương thức",
      cell: (row) =>
        row.payment_method ? (
          <span>{row.payment_method}</span>
        ) : (
          <span className="text-muted-foreground">&mdash;</span>
        ),
    },
    {
      key: "status",
      header: "Trạng thái",
      cell: (row) => <StatusBadge type="payment" status={row.status} />,
    },
    {
      key: "created_date",
      header: "Ngày tạo",
      cell: (row) =>
        row.created_date ? (
          formatDate(row.created_date)
        ) : (
          <span className="text-muted-foreground">&mdash;</span>
        ),
    },
    {
      key: "actions",
      header: "Hành động",
      className: "text-right w-[160px]",
      cell: (row) => (
        <div className="flex items-center justify-end gap-1">
          {/* Confirm button — only for Pending (0) */}
          {row.status === 0 && (
            <Button
              variant="ghost"
              size="icon"
              className="rounded-xl h-8 w-8 text-green-600 hover:text-green-600"
              onClick={() => onConfirm(row.payment_id)}
              disabled={isConfirming}
              title="Xác nhận thanh toán"
            >
              <CheckCircle className="h-4 w-4" />
            </Button>
          )}
          {/* Cancel button — only for Pending (0) */}
          {row.status === 0 && (
            <Button
              variant="ghost"
              size="icon"
              className="rounded-xl h-8 w-8 text-destructive hover:text-destructive"
              onClick={() => onCancel(row.payment_id)}
              disabled={isCancelling}
              title="Hủy thanh toán"
            >
              <XCircle className="h-4 w-4" />
            </Button>
          )}
          {/* Show dash when no actions available */}
          {row.status !== 0 && (
            <span className="text-muted-foreground text-sm px-2">&mdash;</span>
          )}
        </div>
      ),
    },
  ];
}
