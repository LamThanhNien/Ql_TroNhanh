"use client";

import { useState } from "react";
import { toast } from "sonner";
import { useQuery } from "@tanstack/react-query";
import { Eye, QrCode, Copy, CheckCircle2, ZoomIn, Banknote, Building2, Hash, FileText } from "lucide-react";

import { tenantApi } from "@/features/tenant/api";
import { extractApiResponse, extractData } from "@/lib/api";
import { formatCurrency, formatDate } from "@/lib/utils";
import type { BillResponse, PaginationMeta } from "@/types";

import { DataTable, Column } from "@/components/shared/DataTable";
import { PageHeader } from "@/components/shared/PageHeader";
import { StatusBadge } from "@/components/shared/StatusBadge";

import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
} from "@/components/ui/sheet";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";

// ─── QR payment data type ─────────────────────────────────────────────────────

interface PaymentQrData {
  paid: boolean;
  qr_url: string | null;
  payment_content: string | null;
  amount?: number;
  bank_short_code?: string;
  bank_account_number?: string;
  bank_account_name?: string;
  message?: string;
}

// ─── Detailed bill data (fetched separately from list) ────────────────────────

interface BillDetailFull {
  bill_id: number;
  month: number;
  year: number;
  total_amount: number;
  due_date?: string;
  paid: number;
  details: Array<{
    type: string;
    description?: string;
    quantity: number;
    unit_price: number;
    amount: number;
  }>;
  payments: Array<{
    payment_id: number;
    amount_paid: number;
    payment_method?: string;
    status?: number;
    created_date?: string;
  }>;
}

function useBillDetail(billId: number | null) {
  return useQuery({
    queryKey: ["tenant", "bill-detail-full", billId],
    queryFn: () => tenantApi.myBillDetail(billId!).then(extractData<BillDetailFull>),
    enabled: billId != null,
  });
}

// ─── Bill detail breakdown table ──────────────────────────────────────────────

function BillDetailTable({ billId }: { billId: number }) {
  const { data, isLoading } = useBillDetail(billId);

  if (isLoading) {
    return <p className="text-sm text-muted-foreground py-2">Đang tải chi tiết...</p>;
  }

  if (!data || data.details.length === 0) {
    return <p className="text-sm text-muted-foreground py-2">Không có chi tiết khoản phí</p>;
  }

  return (
    <div className="rounded-md border overflow-hidden">
      <Table>
        <TableHeader>
          <TableRow className="bg-muted/50">
            <TableHead className="text-xs">Loại</TableHead>
            <TableHead className="text-xs">Mô tả</TableHead>
            <TableHead className="text-xs text-right">SL</TableHead>
            <TableHead className="text-xs text-right">Đơn giá</TableHead>
            <TableHead className="text-xs text-right">Thành tiền</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {data.details.map((d, idx) => (
            <TableRow key={idx}>
              <TableCell className="text-xs font-medium">{d.type}</TableCell>
              <TableCell className="text-xs text-muted-foreground">{d.description ?? "—"}</TableCell>
              <TableCell className="text-xs text-right">{d.quantity}</TableCell>
              <TableCell className="text-xs text-right">{formatCurrency(d.unit_price)}</TableCell>
              <TableCell className="text-xs text-right font-semibold">{formatCurrency(d.amount)}</TableCell>
            </TableRow>
          ))}
          <TableRow className="bg-muted/30">
            <TableCell colSpan={4} className="text-xs text-right font-semibold pr-4">
              Tổng cộng
            </TableCell>
            <TableCell className="text-xs text-right font-bold text-primary">
              {formatCurrency(data.total_amount)}
            </TableCell>
          </TableRow>
        </TableBody>
      </Table>
    </div>
  );
}

// ─── QR Zoom Dialog ───────────────────────────────────────────────────────────

function QrZoomDialog({
  open,
  onOpenChange,
  qrData,
  bill,
}: {
  open: boolean;
  onOpenChange: (v: boolean) => void;
  qrData: PaymentQrData;
  bill: BillResponse;
}) {
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    if (qrData.payment_content) {
      navigator.clipboard.writeText(qrData.payment_content);
      setCopied(true);
      toast.success("Đã sao chép nội dung chuyển khoản");
      setTimeout(() => setCopied(false), 2000);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>
            Thanh toán hóa đơn — Tháng {String(bill.month).padStart(2, "0")}/{bill.year}
          </DialogTitle>
        </DialogHeader>

        <div className="space-y-5">
          {/* Large QR */}
          <div className="flex justify-center">
            <div className="rounded-2xl border shadow-md overflow-hidden bg-white p-3">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={qrData.qr_url!}
                alt="VietQR payment code"
                className="h-64 w-64 object-contain"
              />
            </div>
          </div>

          <p className="text-center text-sm text-muted-foreground">
            Quét mã QR bằng ứng dụng ngân hàng để thanh toán
          </p>

          {/* Payment detail — like landlord view */}
          <div className="rounded-lg border divide-y text-sm">
            {qrData.bank_short_code && (
              <div className="flex items-center justify-between px-4 py-3">
                <span className="flex items-center gap-2 text-muted-foreground">
                  <Building2 className="h-3.5 w-3.5" />
                  Ngân hàng
                </span>
                <span className="font-semibold">{qrData.bank_short_code}</span>
              </div>
            )}
            {qrData.bank_account_number && (
              <div className="flex items-center justify-between px-4 py-3">
                <span className="flex items-center gap-2 text-muted-foreground">
                  <Hash className="h-3.5 w-3.5" />
                  Số tài khoản
                </span>
                <span className="font-mono font-medium">{qrData.bank_account_number}</span>
              </div>
            )}
            {qrData.bank_account_name && (
              <div className="flex items-center justify-between px-4 py-3">
                <span className="flex items-center gap-2 text-muted-foreground">
                  <FileText className="h-3.5 w-3.5" />
                  Chủ tài khoản
                </span>
                <span className="font-medium">{qrData.bank_account_name}</span>
              </div>
            )}
            {qrData.amount != null && (
              <div className="flex items-center justify-between px-4 py-3 bg-primary/5">
                <span className="flex items-center gap-2 text-muted-foreground">
                  <Banknote className="h-3.5 w-3.5" />
                  Số tiền
                </span>
                <span className="font-bold text-primary text-base">
                  {formatCurrency(qrData.amount)}
                </span>
              </div>
            )}
          </div>

          {/* Payment content to copy */}
          {qrData.payment_content && (
            <div>
              <p className="text-xs text-muted-foreground mb-1">Nội dung chuyển khoản</p>
              <div className="flex items-center gap-2 rounded-md border px-3 py-2">
                <QrCode className="h-4 w-4 shrink-0 text-muted-foreground" />
                <span className="flex-1 font-mono text-xs">{qrData.payment_content}</span>
                <Button variant="ghost" size="icon" className="rounded-xl h-7 w-7 shrink-0" onClick={handleCopy}>
                  {copied ? (
                    <CheckCircle2 className="h-4 w-4 text-emerald-500" />
                  ) : (
                    <Copy className="h-4 w-4" />
                  )}
                </Button>
              </div>
              <p className="text-xs text-muted-foreground mt-1.5">
                Nhập đúng nội dung chuyển khoản để hệ thống tự xác nhận
              </p>
            </div>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
}

// ─── QR Payment panel (inside Sheet) ─────────────────────────────────────────

function PaymentQrPanel({
  billId,
  bill,
}: {
  billId: number;
  bill: BillResponse;
}) {
  const [copied, setCopied] = useState(false);
  const [zoomOpen, setZoomOpen] = useState(false);

  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ["tenant", "bill-qr", billId],
    queryFn: () => tenantApi.billPaymentQr(billId).then(extractData<PaymentQrData>),
  });

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-8 text-muted-foreground text-sm">
        Đang tải mã QR...
      </div>
    );
  }

  if (isError || !data) {
    return (
      <div className="rounded-md border border-dashed p-4 text-center space-y-2">
        <p className="text-sm text-muted-foreground">Không thể tải mã QR</p>
        <Button variant="outline" size="sm" className="rounded-xl" onClick={() => refetch()}>
          Thử lại
        </Button>
      </div>
    );
  }

  if (data.paid) {
    return (
      <div className="flex flex-col items-center gap-2 py-6 text-emerald-600">
        <CheckCircle2 className="h-8 w-8" />
        <p className="text-sm font-medium">Hóa đơn đã được thanh toán</p>
      </div>
    );
  }

  if (!data.qr_url) {
    return (
      <div className="rounded-md border border-dashed p-4 text-center text-sm text-muted-foreground">
        {data.message ?? "Chưa cấu hình tài khoản ngân hàng"}
      </div>
    );
  }

  const handleCopy = () => {
    if (data.payment_content) {
      navigator.clipboard.writeText(data.payment_content);
      setCopied(true);
      toast.success("Đã sao chép nội dung chuyển khoản");
      setTimeout(() => setCopied(false), 2000);
    }
  };

  return (
    <>
      <div className="space-y-4">
        {/* QR image — click to zoom */}
        <div className="flex flex-col items-center gap-2">
          <button
            type="button"
            onClick={() => setZoomOpen(true)}
            className="group relative h-52 w-52 rounded-xl overflow-hidden border shadow-sm cursor-zoom-in transition-transform hover:scale-[1.02]"
            title="Nhấn để phóng to"
          >
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={data.qr_url}
              alt="VietQR payment code"
              className="h-full w-full object-contain"
            />
            <div className="absolute inset-0 bg-black/0 group-hover:bg-black/10 transition-colors flex items-center justify-center">
              <ZoomIn className="h-6 w-6 text-white opacity-0 group-hover:opacity-100 transition-opacity drop-shadow" />
            </div>
          </button>
          <p className="text-xs text-muted-foreground">
            Quét mã QR để thanh toán · <span className="underline cursor-pointer" onClick={() => setZoomOpen(true)}>Phóng to</span>
          </p>
        </div>

        <div className="rounded-md bg-muted/50 p-3 space-y-1 text-sm">
          {data.bank_short_code && (
            <div className="flex justify-between">
              <span className="text-muted-foreground">Ngân hàng</span>
              <span className="font-medium">{data.bank_short_code}</span>
            </div>
          )}
          {data.bank_account_number && (
            <div className="flex justify-between">
              <span className="text-muted-foreground">Số tài khoản</span>
              <span className="font-medium font-mono">{data.bank_account_number}</span>
            </div>
          )}
          {data.bank_account_name && (
            <div className="flex justify-between">
              <span className="text-muted-foreground">Chủ tài khoản</span>
              <span className="font-medium">{data.bank_account_name}</span>
            </div>
          )}
          {data.amount != null && (
            <div className="flex justify-between">
              <span className="text-muted-foreground">Số tiền</span>
              <span className="font-semibold text-primary">{formatCurrency(data.amount)}</span>
            </div>
          )}
        </div>

        {data.payment_content && (
          <div className="flex items-center gap-2 rounded-md border px-3 py-2 text-sm">
            <QrCode className="h-4 w-4 shrink-0 text-muted-foreground" />
            <span className="flex-1 font-mono text-xs truncate">{data.payment_content}</span>
            <Button variant="ghost" size="icon" className="h-7 w-7 shrink-0" onClick={handleCopy}>
              {copied ? (
                <CheckCircle2 className="h-4 w-4 text-emerald-500" />
              ) : (
                <Copy className="h-4 w-4" />
              )}
            </Button>
          </div>
        )}

        <p className="text-xs text-muted-foreground text-center">
          Nhập đúng nội dung chuyển khoản để hệ thống tự xác nhận
        </p>
      </div>

      {/* Zoom dialog */}
      <QrZoomDialog
        open={zoomOpen}
        onOpenChange={setZoomOpen}
        qrData={data}
        bill={bill}
      />
    </>
  );
}

// ─── Main page ────────────────────────────────────────────────────────────────

export default function TenantBillsPage() {
  const [page, setPage] = useState(1);
  const [detailOpen, setDetailOpen] = useState(false);
  const [selectedBill, setSelectedBill] = useState<BillResponse | null>(null);
  const [showQr, setShowQr] = useState(false);

  // ── Query ─────────────────────────────────────────────────────────────────
  const { data: queryData, isLoading } = useQuery({
    queryKey: ["tenant", "my-bills", page],
    queryFn: () =>
      tenantApi
        .myBills({ page, page_size: 10 })
        .then(extractApiResponse<BillResponse[]>),
  });

  const bills: BillResponse[] = (queryData?.data as BillResponse[]) ?? [];
  const pagination: PaginationMeta | null = queryData?.pagination ?? null;

  // ── Handlers ──────────────────────────────────────────────────────────────
  const handleViewDetail = (bill: BillResponse) => {
    setSelectedBill(bill);
    setShowQr(false);
    setDetailOpen(true);
  };

  // ── Columns ───────────────────────────────────────────────────────────────
  const columns: Column<BillResponse>[] = [
    {
      key: "month_year",
      header: "Tháng/Năm",
      cell: (row) => (
        <span className="font-medium">
          {String(row.month).padStart(2, "0")}/{row.year}
        </span>
      ),
    },
    {
      key: "total_amount",
      header: "Tổng tiền",
      cell: (row) => (
        <span className="font-semibold">{formatCurrency(row.total_amount)}</span>
      ),
    },
    {
      key: "due_date",
      header: "Hạn thanh toán",
      cell: (row) =>
        row.due_date ? (
          formatDate(row.due_date)
        ) : (
          <span className="text-muted-foreground">—</span>
        ),
    },
    {
      key: "paid",
      header: "Trạng thái",
      cell: (row) => <StatusBadge type="bill" status={row.paid} />,
    },
    {
      key: "actions",
      header: "",
      className: "text-right w-[120px]",
      cell: (row) => (
        <div className="flex gap-1 justify-end">
          {row.paid === 0 && (
            <Button
              variant="outline"
              size="icon"
              className="rounded-xl h-8 w-8"
              onClick={() => { setSelectedBill(row); setShowQr(true); setDetailOpen(true); }}
              title="Thanh toán QR"
            >
              <QrCode className="h-4 w-4" />
            </Button>
          )}
          <Button
            variant="ghost"
            size="icon"
            className="rounded-xl h-8 w-8"
            onClick={() => handleViewDetail(row)}
            title="Xem chi tiết"
          >
            <Eye className="h-4 w-4" />
          </Button>
        </div>
      ),
    },
  ];

  // ── Render ────────────────────────────────────────────────────────────────
  return (
    <div className="space-y-6 animate-fade-in">
      <PageHeader
        title="Hóa đơn của tôi"
        description="Xem lịch sử hóa đơn hàng tháng của bạn"
      />

      <DataTable<BillResponse>
        columns={columns}
        data={bills}
        loading={isLoading}
        pagination={pagination}
        onPageChange={(p) => setPage(p)}
        keyExtractor={(r) => r.bill_id}
        emptyMessage="Chưa có hóa đơn nào"
      />

      {/* Bill detail sheet */}
      <Sheet open={detailOpen} onOpenChange={setDetailOpen}>
        <SheetContent className="w-full sm:max-w-2xl overflow-y-auto">
          <SheetHeader>
            <SheetTitle>
              Chi tiết hóa đơn{" "}
              {selectedBill
                ? `— Tháng ${String(selectedBill.month).padStart(2, "0")}/${selectedBill.year}`
                : ""}
            </SheetTitle>
          </SheetHeader>

          {selectedBill && (
            <div className="mt-6 space-y-6">
              {/* Tabs: detail / QR */}
              <div className="flex gap-2">
                <Button
                  variant={showQr ? "ghost" : "secondary"}
                  size="sm"
                  className="rounded-xl"
                  onClick={() => setShowQr(false)}
                >
                  Chi tiết
                </Button>
                {selectedBill.paid === 0 && (
                  <Button
                    variant={showQr ? "secondary" : "ghost"}
                    size="sm"
                    className="rounded-xl"
                    onClick={() => setShowQr(true)}
                  >
                    <QrCode className="mr-1 h-4 w-4" />
                    Thanh toán QR
                  </Button>
                )}
              </div>

              <Separator />

              {showQr ? (
                <PaymentQrPanel billId={selectedBill.bill_id} bill={selectedBill} />
              ) : (
                <>
                  {/* Summary */}
                  <div className="grid grid-cols-2 gap-4 text-sm">
                    <div>
                      <p className="text-muted-foreground">Tổng tiền</p>
                      <p className="font-semibold text-base">
                        {formatCurrency(selectedBill.total_amount)}
                      </p>
                    </div>
                    <div>
                      <p className="text-muted-foreground">Trạng thái</p>
                      <div className="mt-1">
                        <StatusBadge type="bill" status={selectedBill.paid} />
                      </div>
                    </div>
                    <div>
                      <p className="text-muted-foreground">Hạn thanh toán</p>
                      <p className="font-medium">
                        {selectedBill.due_date
                          ? formatDate(selectedBill.due_date)
                          : "—"}
                      </p>
                    </div>
                    {selectedBill.created_date && (
                      <div>
                        <p className="text-muted-foreground">Ngày tạo</p>
                        <p className="font-medium">
                          {formatDate(selectedBill.created_date)}
                        </p>
                      </div>
                    )}
                  </div>

                  {/* Details table — fetched from detail endpoint */}
                  <div>
                    <h3 className="text-sm font-semibold mb-3">
                      Chi tiết các khoản phí
                    </h3>
                    <BillDetailTable billId={selectedBill.bill_id} />
                  </div>
                </>
              )}
            </div>
          )}
        </SheetContent>
      </Sheet>
    </div>
  );
}
