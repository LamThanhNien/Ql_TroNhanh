"use client";

import { useState } from "react";
import { toast } from "sonner";
import { Plus } from "lucide-react";

import { useAuth } from "@/lib/auth";
import { usePayments, useConfirmPayment, useCancelPayment } from "@/features/payments/hooks";
import type { PaymentResponse } from "@/features/payments/types";

import { getPaymentColumns } from "@/features/payments/components/PaymentColumns";
import { PaymentFormDialog } from "@/features/payments/components/PaymentFormDialog";

import { DataTable } from "@/components/shared/DataTable";
import { PageHeader } from "@/components/shared/PageHeader";

import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Button } from "@/components/ui/button";

// ─── Constants ───────────────────────────────────────────────────────────────

const STATUS_OPTIONS = [
  { value: "all", label: "Tất cả trạng thái" },
  { value: "0", label: "Chờ xác nhận" },
  { value: "1", label: "Đã xác nhận" },
  { value: "2", label: "Đã hủy" },
] as const;

// ─── Main page component ──────────────────────────────────────────────────────

export default function PaymentsPage() {
  const { isLandlord } = useAuth();
  const landlordView = isLandlord();

  // Filter / pagination state
  const [page, setPage] = useState(1);
  // Landlord chỉ thấy giao dịch chờ xác nhận (tiền mặt). Admin có thể lọc.
  const [filterStatus, setFilterStatus] = useState<string>(
    landlordView ? "0" : "all",
  );
  const [createOpen, setCreateOpen] = useState(false);

  // ── Query & mutations ──────────────────────────────────────────────────────
  const effectiveStatus = landlordView ? "0" : filterStatus;
  const filters = {
    page,
    page_size: 10,
    ...(effectiveStatus !== "all" ? { status: Number(effectiveStatus) } : {}),
  };

  const { data, isLoading } = usePayments(filters);
  const payments = data?.items ?? [];
  const pagination = data?.pagination ?? null;

  const confirmMutation = useConfirmPayment();
  const cancelMutation = useCancelPayment();

  // ── Handlers ───────────────────────────────────────────────────────────────
  const handleConfirm = (id: number) => {
    confirmMutation.mutate(id, {
      onSuccess: () => toast.success("Xác nhận thanh toán thành công"),
      onError: (err: Error) => toast.error(err.message ?? "Xác nhận thanh toán thất bại"),
    });
  };

  const handleCancel = (id: number) => {
    cancelMutation.mutate(id, {
      onSuccess: () => toast.success("Đã hủy thanh toán"),
      onError: (err: Error) => toast.error(err.message ?? "Hủy thanh toán thất bại"),
    });
  };

  // ── Columns ────────────────────────────────────────────────────────────────
  const columns = getPaymentColumns({
    onConfirm: handleConfirm,
    onCancel: handleCancel,
    isConfirming: confirmMutation.isPending,
    isCancelling: cancelMutation.isPending,
  });

  // ── Render ─────────────────────────────────────────────────────────────────
  return (
    <div className="space-y-6 animate-fade-in">
      <PageHeader
        title={landlordView ? "Giao dịch chờ xác nhận" : "Quản lý thanh toán"}
        description={
          landlordView
            ? "Các khoản tiền mặt khách thuê đã trả, chờ chủ trọ xác nhận"
            : "Theo dõi và xác nhận các khoản thanh toán hóa đơn"
        }
        action={
          <Button className="rounded-xl h-11 text-[15px] font-semibold btn-press tap-target" onClick={() => setCreateOpen(true)}>
            <Plus className="mr-2 h-4 w-4" />
            Ghi thanh toán
          </Button>
        }
      />

      {/* Filter bar (admin only) */}
      {!landlordView && (
        <div className="flex flex-col sm:flex-row gap-3">
          <Select
            value={filterStatus}
            onValueChange={(v) => { setFilterStatus(v); setPage(1); }}
          >
            <SelectTrigger className="rounded-xl h-11 sm:w-[220px]">
              <SelectValue placeholder="Trạng thái" />
            </SelectTrigger>
            <SelectContent>
              {STATUS_OPTIONS.map((opt) => (
                <SelectItem key={opt.value} value={opt.value}>{opt.label}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      )}

      <DataTable<PaymentResponse>
        columns={columns}
        data={payments}
        loading={isLoading}
        pagination={pagination}
        onPageChange={(p) => setPage(p)}
        keyExtractor={(r) => r.payment_id}
        emptyMessage="Không có thanh toán nào"
      />

      <PaymentFormDialog
        open={createOpen}
        onOpenChange={setCreateOpen}
      />
    </div>
  );
}
