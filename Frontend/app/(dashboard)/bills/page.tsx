"use client";

import { useState } from "react";
import { toast } from "sonner";
import { Plus, FileDown } from "lucide-react";

import {
  useBills,
  useDeleteBill,
  useSendBillNotification,
  useSignInvoice,
  useVerifyInvoiceSignature,
} from "@/features/bills/hooks";
import { billsApi } from "@/features/bills/api";
import type {
  BillResponse,
  BillDetailResponse,
  VerifyInvoiceSignatureResponse,
} from "@/features/bills/types";

import { getBillColumns } from "@/features/bills/components/BillColumns";
import { GenerateBillDialog } from "@/features/bills/components/GenerateBillDialog";
import { BulkExportDialog } from "@/features/bills/components/BulkExportDialog";

import { DataTable } from "@/components/shared/DataTable";
import { PageHeader } from "@/components/shared/PageHeader";
import { StatusBadge } from "@/components/shared/StatusBadge";
import { ConfirmDialog } from "@/components/shared/ConfirmDialog";

import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
} from "@/components/ui/sheet";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { formatCurrency, formatDate } from "@/lib/utils";

// ─── Constants ───────────────────────────────────────────────────────────────

const MONTH_OPTIONS = Array.from({ length: 12 }, (_, i) => ({
  value: String(i + 1),
  label: `Tháng ${i + 1}`,
}));

const PAID_OPTIONS = [
  { value: "all", label: "Tất cả" },
  { value: "0", label: "Chưa thanh toán" },
  { value: "1", label: "Đã thanh toán" },
] as const;

// ─── Main page component ──────────────────────────────────────────────────────

export default function BillsPage() {
  // Filter / pagination state
  const [page, setPage] = useState(1);
  const [filterMonth, setFilterMonth] = useState<string>("all");
  const [filterYear, setFilterYear] = useState<string>("");
  const [filterPaid, setFilterPaid] = useState<string>("all");

  // Dialog state
  const [generateOpen, setGenerateOpen] = useState(false);
  const [bulkExportOpen, setBulkExportOpen] = useState(false);
  const [detailSheetOpen, setDetailSheetOpen] = useState(false);
  const [selectedBill, setSelectedBill] = useState<BillResponse | null>(null);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deletingBill, setDeletingBill] = useState<BillResponse | null>(null);

  // ── Query & mutations ──────────────────────────────────────────────────────
  const filters = {
    page,
    page_size: 10,
    ...(filterMonth !== "all" ? { month: Number(filterMonth) } : {}),
    ...(filterYear.trim() ? { year: Number(filterYear.trim()) } : {}),
    ...(filterPaid !== "all" ? { paid: Number(filterPaid) } : {}),
  };

  const { data, isLoading } = useBills(filters);
  const bills = data?.items ?? [];
  const pagination = data?.pagination ?? null;

  const deleteMutation = useDeleteBill();
  const sendNotificationMutation = useSendBillNotification();
  const signMutation = useSignInvoice();
  const verifyMutation = useVerifyInvoiceSignature();
  const [verifyResult, setVerifyResult] = useState<VerifyInvoiceSignatureResponse | null>(null);

  // ── Handlers ───────────────────────────────────────────────────────────────
  const handleViewDetail = async (bill: BillResponse) => {
    if (!bill.details || bill.details.length === 0) {
      try {
        const res = await billsApi.get(bill.bill_id);
        const fullBill = res.data?.data as BillResponse;
        setSelectedBill(fullBill ?? bill);
      } catch {
        setSelectedBill(bill);
      }
    } else {
      setSelectedBill(bill);
    }
    setDetailSheetOpen(true);
  };

  const handleOpenDelete = (bill: BillResponse) => {
    setDeletingBill(bill);
    setDeleteOpen(true);
  };

  const handleSendNotification = (id: number) => {
    sendNotificationMutation.mutate(id, {
      onSuccess: () => toast.success("Đã gửi thông báo"),
      onError: (err: Error) => toast.error(err.message ?? "Gửi thông báo thất bại"),
    });
  };

  const handleExport = async (bill: BillResponse) => {
    try {
      const res = await billsApi.export(bill.bill_id, "pdf");
      const blob = res.data as Blob;
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `hoa-don-${bill.bill_id}-${String(bill.month).padStart(2, "0")}-${bill.year}.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      toast.success("Đã xuất hóa đơn PDF");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Xuất hóa đơn thất bại");
    }
  };

  const handleConfirmDelete = () => {
    if (!deletingBill) return;
    deleteMutation.mutate(deletingBill.bill_id, {
      onSuccess: () => {
        toast.success("Xóa hóa đơn thành công");
        setDeleteOpen(false);
        setDeletingBill(null);
      },
      onError: (err: Error) => toast.error(err.message ?? "Xóa hóa đơn thất bại"),
    });
  };

  const handleSignInvoice = (bill: BillResponse) => {
    if (
      !confirm(
        `Ký số hóa đơn #${bill.bill_id} (${String(bill.month).padStart(2, "0")}/${bill.year})? Sau khi ký, hóa đơn không thể chỉnh sửa.`,
      )
    ) {
      return;
    }
    signMutation.mutate(bill.bill_id, {
      onSuccess: () => toast.success("Đã ký số hóa đơn"),
      onError: (err: Error) => toast.error(err.message ?? "Ký số thất bại"),
    });
  };

  const handleDownloadXml = async (bill: BillResponse) => {
    try {
      const res = await billsApi.downloadXml(bill.bill_id);
      const blob = res.data as Blob;
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      const suffix = bill.invoice_no
        ? `${bill.invoice_symbol ?? "NO"}-${bill.invoice_no}`
        : `${bill.bill_id}`;
      a.download = `hoa-don-${suffix}.xml`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      toast.success("Đã tải XML đã ký");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Tải XML thất bại");
    }
  };

  const handleVerifySignature = (bill: BillResponse) => {
    setVerifyResult(null);
    verifyMutation.mutate(bill.bill_id, {
      onSuccess: (result) =>
        setVerifyResult(result as VerifyInvoiceSignatureResponse),
      onError: (err: Error) => toast.error(err.message ?? "Xác minh thất bại"),
    });
  };

  // ── Columns ────────────────────────────────────────────────────────────────
  const columns = getBillColumns({
    onViewDetail: handleViewDetail,
    onSendNotification: handleSendNotification,
    onDelete: handleOpenDelete,
    onExport: handleExport,
    onSignInvoice: handleSignInvoice,
    onDownloadXml: handleDownloadXml,
    isSendingNotification: sendNotificationMutation.isPending,
    isSigning: signMutation.isPending,
  });

  // ── Render ─────────────────────────────────────────────────────────────────
  return (
    <div className="space-y-6 animate-fade-in">
      <PageHeader
        title="Quản lý hóa đơn"
        description="Xem và quản lý hóa đơn hàng tháng của tất cả hợp đồng"
        action={
          <div className="flex gap-2">
            <Button
              variant="outline"
              className="rounded-xl h-11 text-[15px] font-semibold btn-press tap-target"
              onClick={() => setBulkExportOpen(true)}
            >
              <FileDown className="mr-2 h-4 w-4" />
              Xuất hàng loạt
            </Button>
            <Button
              className="rounded-xl h-11 text-[15px] font-semibold btn-press tap-target"
              onClick={() => setGenerateOpen(true)}
            >
              <Plus className="mr-2 h-4 w-4" />
              Tạo hóa đơn
            </Button>
          </div>
        }
      />

      {/* Filter bar */}
      <div className="flex flex-col sm:flex-row gap-3">
        <Select
          value={filterMonth}
          onValueChange={(v) => { setFilterMonth(v); setPage(1); }}
        >
          <SelectTrigger className="rounded-xl h-11 sm:w-[160px]">
            <SelectValue placeholder="Chọn tháng" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">Tất cả tháng</SelectItem>
            {MONTH_OPTIONS.map((opt) => (
              <SelectItem key={opt.value} value={opt.value}>{opt.label}</SelectItem>
            ))}
          </SelectContent>
        </Select>

        <Input
          type="number"
          placeholder="Năm (VD: 2025)"
          value={filterYear}
          onChange={(e) => { setFilterYear(e.target.value); setPage(1); }}
          className="rounded-xl h-11 text-[15px] sm:w-[160px]"
        />

        <Select
          value={filterPaid}
          onValueChange={(v) => { setFilterPaid(v); setPage(1); }}
        >
          <SelectTrigger className="rounded-xl h-11 sm:w-[200px]">
            <SelectValue placeholder="Trạng thái" />
          </SelectTrigger>
          <SelectContent>
            {PAID_OPTIONS.map((opt) => (
              <SelectItem key={opt.value} value={opt.value}>{opt.label}</SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      <DataTable<BillResponse>
        columns={columns}
        data={bills}
        loading={isLoading}
        pagination={pagination}
        onPageChange={(p) => setPage(p)}
        keyExtractor={(r) => r.bill_id}
        emptyMessage="Không có hóa đơn nào"
      />

      <GenerateBillDialog
        open={generateOpen}
        onOpenChange={setGenerateOpen}
      />

      <BulkExportDialog
        open={bulkExportOpen}
        onOpenChange={setBulkExportOpen}
      />

      {/* Bill detail sheet */}
      <Sheet open={detailSheetOpen} onOpenChange={setDetailSheetOpen}>
        <SheetContent className="w-full sm:max-w-2xl overflow-y-auto">
          <SheetHeader>
            <SheetTitle>
              Chi tiết hóa đơn{" "}
              {selectedBill
                ? `#${selectedBill.bill_id} — ${String(selectedBill.month).padStart(2, "0")}/${selectedBill.year}`
                : ""}
            </SheetTitle>
          </SheetHeader>
          {selectedBill && (
            <div className="mt-6 space-y-6">
              <div className="grid grid-cols-2 gap-4 text-sm">
                <div>
                  <p className="text-muted-foreground">Hợp đồng</p>
                  <p className="font-medium">HĐ #{selectedBill.contract_id}</p>
                </div>
                <div>
                  <p className="text-muted-foreground">Tổng tiền</p>
                  <p className="font-medium">{formatCurrency(selectedBill.total_amount)}</p>
                </div>
                <div>
                  <p className="text-muted-foreground">Hạn thanh toán</p>
                  <p className="font-medium">
                    {selectedBill.due_date ? formatDate(selectedBill.due_date) : "—"}
                  </p>
                </div>
                <div>
                  <p className="text-muted-foreground">Trạng thái</p>
                  <StatusBadge type="bill" status={selectedBill.paid} />
                </div>
                {selectedBill.created_date && (
                  <div>
                    <p className="text-muted-foreground">Ngày tạo</p>
                    <p className="font-medium">{formatDate(selectedBill.created_date)}</p>
                  </div>
                )}
              </div>

              {selectedBill.signature_status === 1 && (
                <div className="rounded-xl border bg-emerald-50 p-4 dark:bg-emerald-900/20">
                  <p className="mb-2 text-sm font-semibold text-emerald-800 dark:text-emerald-200">
                    Hóa đơn đã ký số
                  </p>
                  <div className="grid grid-cols-2 gap-2 text-sm">
                    <div>
                      <p className="text-muted-foreground">Số hóa đơn</p>
                      <p className="font-mono">
                        {selectedBill.invoice_symbol}/{selectedBill.invoice_no}
                      </p>
                    </div>
                    <div>
                      <p className="text-muted-foreground">Thời điểm ký</p>
                      <p className="font-medium">
                        {selectedBill.signed_at ? formatDate(selectedBill.signed_at) : "—"}
                      </p>
                    </div>
                    <div className="col-span-2">
                      <p className="text-muted-foreground">Serial chứng thư</p>
                      <p className="break-all font-mono text-xs">
                        {selectedBill.signer_cert_serial ?? "—"}
                      </p>
                    </div>
                  </div>
                  <div className="mt-3 flex flex-wrap gap-2">
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => handleDownloadXml(selectedBill)}
                    >
                      Tải XML đã ký
                    </Button>
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => handleVerifySignature(selectedBill)}
                      disabled={verifyMutation.isPending}
                    >
                      {verifyMutation.isPending ? "Đang xác minh..." : "Xác minh chữ ký"}
                    </Button>
                  </div>
                  {verifyResult && verifyResult.bill_id === selectedBill.bill_id && (
                    <div
                      className={`mt-3 rounded-md p-3 text-sm ${
                        verifyResult.signature_valid && verifyResult.hash_match
                          ? "bg-emerald-100 text-emerald-900 dark:bg-emerald-900/30 dark:text-emerald-200"
                          : "bg-red-100 text-red-900 dark:bg-red-900/30 dark:text-red-200"
                      }`}
                    >
                      <p className="font-semibold">
                        {verifyResult.signature_valid && verifyResult.hash_match
                          ? "Chữ ký hợp lệ và nội dung khớp hash"
                          : "Phát hiện vấn đề về chữ ký hoặc nội dung"}
                      </p>
                      <ul className="mt-1 list-inside list-disc text-xs">
                        <li>
                          Chữ ký XML: {verifyResult.signature_valid ? "hợp lệ" : "KHÔNG hợp lệ"}
                        </li>
                        <li>Hash khớp: {verifyResult.hash_match ? "có" : "KHÔNG"}</li>
                        {verifyResult.error && <li>Lỗi: {verifyResult.error}</li>}
                      </ul>
                    </div>
                  )}
                </div>
              )}
              {selectedBill.signature_status === 2 && (
                <div className="rounded-xl border bg-amber-50 p-4 text-sm dark:bg-amber-900/20">
                  <p className="font-semibold text-amber-900 dark:text-amber-200">
                    Chữ ký đã bị hủy
                  </p>
                  <p className="mt-1 text-muted-foreground">
                    Hóa đơn này không còn giá trị pháp lý. Vui lòng tạo hóa đơn thay thế.
                  </p>
                </div>
              )}

              <div>
                <h3 className="text-sm font-semibold mb-3">Chi tiết các khoản phí</h3>
                {selectedBill.details && selectedBill.details.length > 0 ? (
                  <div className="rounded-md border">
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead>Loại</TableHead>
                          <TableHead>Mô tả</TableHead>
                          <TableHead className="text-right">SL</TableHead>
                          <TableHead className="text-right">Đơn giá</TableHead>
                          <TableHead className="text-right">Thành tiền</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {selectedBill.details.map((detail: BillDetailResponse) => (
                          <TableRow key={detail.detail_id}>
                            <TableCell className="font-medium">{detail.type}</TableCell>
                            <TableCell className="text-muted-foreground">
                              {detail.description ?? "—"}
                            </TableCell>
                            <TableCell className="text-right">{detail.quantity}</TableCell>
                            <TableCell className="text-right">
                              {formatCurrency(detail.unit_price)}
                            </TableCell>
                            <TableCell className="text-right font-medium">
                              {formatCurrency(detail.amount)}
                            </TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  </div>
                ) : (
                  <p className="text-sm text-muted-foreground">Không có chi tiết</p>
                )}
              </div>
            </div>
          )}
        </SheetContent>
      </Sheet>

      <ConfirmDialog
        open={deleteOpen}
        onOpenChange={setDeleteOpen}
        title="Xóa hóa đơn"
        description={
          deletingBill
            ? `Bạn có chắc muốn xóa hóa đơn #${deletingBill.bill_id} (${String(deletingBill.month).padStart(2, "0")}/${deletingBill.year}) không? Hành động này không thể hoàn tác.`
            : "Bạn có chắc muốn xóa hóa đơn này không?"
        }
        onConfirm={handleConfirmDelete}
        loading={deleteMutation.isPending}
        confirmLabel="Xóa"
        variant="destructive"
      />
    </div>
  );
}
