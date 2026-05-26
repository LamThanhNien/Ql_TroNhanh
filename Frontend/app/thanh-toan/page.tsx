"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  ArrowLeft,
  Building2,
  CheckCircle2,
  Copy,
  CreditCard,
  Eye,
  FileText,
  Hash,
  Phone,
  QrCode,
  Search,
} from "lucide-react";
import { toast } from "sonner";

import { extractData } from "@/lib/api";
import { cn, formatCurrency, formatDate } from "@/lib/utils";
import { publicPaymentsApi } from "@/features/public-payments/api";
import type {
  PublicBillDetailResponse,
  PublicBillSummary,
  PublicPaymentLookupResponse,
  PublicPaymentQrData,
} from "@/features/public-payments/types";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Separator } from "@/components/ui/separator";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";

function BillDetailsSection({
  data,
  error,
  isLoading,
}: {
  data?: PublicBillDetailResponse;
  error?: Error | null;
  isLoading: boolean;
}) {
  if (isLoading) {
    return <p className="text-sm text-muted-foreground">Đang tải chi tiết hóa đơn...</p>;
  }

  if (error) {
    return <p className="text-sm text-red-600">{error.message}</p>;
  }

  if (!data) {
    return <p className="text-sm text-muted-foreground">Chưa có thông tin chi tiết hóa đơn.</p>;
  }

  return (
    <div className="space-y-5">
      <div className="grid gap-3 sm:grid-cols-2">
        <div className="rounded-lg border bg-muted/30 p-4">
          <p className="text-xs uppercase tracking-wide text-muted-foreground">Khách thuê</p>
          <p className="mt-1 font-semibold">{data.customer.full_name ?? "Không xác định"}</p>
          <p className="mt-1 text-sm text-muted-foreground">
            {data.customer.phone ?? "Không có số điện thoại"}
          </p>
        </div>
        <div className="rounded-lg border bg-muted/30 p-4">
          <p className="text-xs uppercase tracking-wide text-muted-foreground">Phòng</p>
          <p className="mt-1 font-semibold">{data.room.room_number ?? "Không xác định"}</p>
          <p className="mt-1 text-sm text-muted-foreground">
            Hạn thanh toán: {formatDate(data.due_date)}
          </p>
        </div>
      </div>

      <div className="rounded-lg border overflow-hidden">
        <Table>
          <TableHeader>
            <TableRow className="bg-muted/40">
              <TableHead>Khoản phí</TableHead>
              <TableHead>Mô tả</TableHead>
              <TableHead className="text-right">Số lượng</TableHead>
              <TableHead className="text-right">Đơn giá</TableHead>
              <TableHead className="text-right">Thành tiền</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {data.details.map((item) => (
              <TableRow key={item.detail_id}>
                <TableCell className="font-medium">{item.type}</TableCell>
                <TableCell>{item.description || "Không có mô tả"}</TableCell>
                <TableCell className="text-right">{item.quantity}</TableCell>
                <TableCell className="text-right">{formatCurrency(item.unit_price)}</TableCell>
                <TableCell className="text-right font-semibold">
                  {formatCurrency(item.amount)}
                </TableCell>
              </TableRow>
            ))}
            <TableRow className="bg-primary/5">
              <TableCell colSpan={4} className="text-right font-semibold">
                Tổng cộng
              </TableCell>
              <TableCell className="text-right text-primary font-bold">
                {formatCurrency(data.total_amount)}
              </TableCell>
            </TableRow>
          </TableBody>
        </Table>
      </div>

      {data.payments.length > 0 && (
        <div className="space-y-2">
          <p className="text-sm font-semibold">Lịch sử thanh toán đã ghi nhận</p>
          <div className="rounded-lg border divide-y">
            {data.payments.map((payment) => (
              <div
                key={payment.payment_id}
                className="flex items-center justify-between gap-4 px-4 py-3 text-sm"
              >
                <div>
                  <p className="font-medium">
                    {payment.payment_method || "Thanh toán"} ·{" "}
                    {payment.status === 1 ? "Thành công" : "Đang chờ xử lý"}
                  </p>
                  <p className="text-muted-foreground">{formatDate(payment.created_date)}</p>
                </div>
                <p className="font-semibold">{formatCurrency(payment.amount_paid)}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function PaymentQrSection({
  bill,
  data,
  error,
  isLoading,
}: {
  bill: PublicBillSummary | null;
  data?: PublicPaymentQrData;
  error?: Error | null;
  isLoading: boolean;
}) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    if (!data?.payment_content) return;
    await navigator.clipboard.writeText(data.payment_content);
    setCopied(true);
    toast.success("Đã sao chép nội dung chuyển khoản");
    window.setTimeout(() => setCopied(false), 2000);
  };

  if (isLoading) {
    return <p className="text-sm text-muted-foreground">Đang tạo mã QR thanh toán...</p>;
  }

  if (error) {
    return <p className="text-sm text-red-600">{error.message}</p>;
  }

  if (!data) {
    return <p className="text-sm text-muted-foreground">Chưa có dữ liệu thanh toán.</p>;
  }

  if (data.paid) {
    return (
      <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-6 text-center text-emerald-700">
        <CheckCircle2 className="mx-auto mb-3 h-10 w-10" />
        <p className="font-semibold">Hóa đơn này đã được thanh toán.</p>
      </div>
    );
  }

  if (!data.qr_url) {
    return (
      <div className="rounded-lg border border-dashed p-6 text-center text-sm text-muted-foreground">
        {data.message ?? "Hiện chưa thể tạo mã QR cho hóa đơn này."}
      </div>
    );
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-col items-center gap-3">
        <div className="rounded-2xl border bg-white p-3 shadow-sm">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={data.qr_url}
            alt={`QR thanh toán hóa đơn ${bill?.bill_id ?? ""}`}
            className="h-64 w-64 object-contain"
          />
        </div>
        <p className="text-sm text-muted-foreground">
          Quét mã bằng ứng dụng ngân hàng để thanh toán nhanh.
        </p>
      </div>

      <div className="rounded-lg border divide-y text-sm">
        {data.bank_short_code && (
          <div className="flex items-center justify-between px-4 py-3">
            <span className="flex items-center gap-2 text-muted-foreground">
              <Building2 className="h-4 w-4" />
              Ngân hàng
            </span>
            <span className="font-semibold">{data.bank_short_code}</span>
          </div>
        )}
        {data.bank_account_number && (
          <div className="flex items-center justify-between px-4 py-3">
            <span className="flex items-center gap-2 text-muted-foreground">
              <Hash className="h-4 w-4" />
              Số tài khoản
            </span>
            <span className="font-mono font-medium">{data.bank_account_number}</span>
          </div>
        )}
        {data.bank_account_name && (
          <div className="flex items-center justify-between px-4 py-3">
            <span className="flex items-center gap-2 text-muted-foreground">
              <FileText className="h-4 w-4" />
              Chủ tài khoản
            </span>
            <span className="font-medium">{data.bank_account_name}</span>
          </div>
        )}
        {data.amount != null && (
          <div className="flex items-center justify-between px-4 py-3 bg-primary/5">
            <span className="flex items-center gap-2 text-muted-foreground">
              <CreditCard className="h-4 w-4" />
              Số tiền
            </span>
            <span className="text-base font-bold text-primary">
              {formatCurrency(data.amount)}
            </span>
          </div>
        )}
      </div>

      {data.payment_content && (
        <div className="rounded-lg border p-4">
          <p className="text-xs uppercase tracking-wide text-muted-foreground">
            Nội dung chuyển khoản
          </p>
          <div className="mt-2 flex items-center gap-2">
            <div className="flex-1 rounded-md bg-muted px-3 py-2 font-mono text-xs sm:text-sm">
              {data.payment_content}
            </div>
            <Button type="button" variant="outline" size="icon" onClick={handleCopy}>
              {copied ? <CheckCircle2 className="h-4 w-4 text-emerald-600" /> : <Copy className="h-4 w-4" />}
            </Button>
          </div>
          <p className="mt-2 text-xs text-muted-foreground">
            Chuyển khoản đúng nội dung để hệ thống tự động đối chiếu thanh toán.
          </p>
        </div>
      )}
    </div>
  );
}

export default function PublicPaymentPage() {
  const [phoneInput, setPhoneInput] = useState("");
  const [submittedPhone, setSubmittedPhone] = useState("");
  const [selectedBillId, setSelectedBillId] = useState<number | null>(null);
  const [activePanel, setActivePanel] = useState<"detail" | "qr">("detail");

  const searchQuery = useQuery({
    queryKey: ["public-payments", "search", submittedPhone],
    queryFn: () =>
      publicPaymentsApi
        .search(submittedPhone)
        .then(extractData<PublicPaymentLookupResponse>),
    enabled: submittedPhone.trim().length > 0,
  });

  const selectedBill =
    searchQuery.data?.bills.find((bill) => bill.bill_id === selectedBillId) ??
    searchQuery.data?.bills[0] ??
    null;
  const effectiveSelectedBillId = selectedBill?.bill_id ?? null;

  const detailQuery = useQuery({
    queryKey: ["public-payments", "detail", submittedPhone, effectiveSelectedBillId],
    queryFn: () =>
      publicPaymentsApi
        .billDetail(effectiveSelectedBillId!, submittedPhone)
        .then(extractData<PublicBillDetailResponse>),
    enabled: submittedPhone.trim().length > 0 && effectiveSelectedBillId != null,
  });

  const qrQuery = useQuery({
    queryKey: ["public-payments", "qr", submittedPhone, effectiveSelectedBillId],
    queryFn: () =>
      publicPaymentsApi
        .billPaymentQr(effectiveSelectedBillId!, submittedPhone)
        .then(extractData<PublicPaymentQrData>),
    enabled:
      activePanel === "qr" &&
      submittedPhone.trim().length > 0 &&
      effectiveSelectedBillId != null,
  });

  const handleSearch = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();

    const nextPhone = phoneInput.trim();
    if (!nextPhone) {
      toast.error("Vui lòng nhập số điện thoại để tra cứu");
      return;
    }

    setActivePanel("detail");
    setSelectedBillId(null);
    if (nextPhone === submittedPhone) {
      void searchQuery.refetch();
      return;
    }
    setSubmittedPhone(nextPhone);
  };

  const bills = searchQuery.data?.bills ?? [];

  return (
    <main className="min-h-screen bg-background text-foreground">
      <div className="mx-auto flex w-full max-w-7xl flex-col gap-6 px-4 py-8 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between gap-4">
          <div className="space-y-2">
            <Link
              href="/login"
              className="inline-flex items-center gap-2 text-sm text-muted-foreground transition-colors hover:text-foreground"
            >
              <ArrowLeft className="h-4 w-4" />
              Quay lại đăng nhập
            </Link>
            <div>
              <h1 className="text-3xl font-bold tracking-tight text-foreground">Tra cứu và thanh toán hóa đơn</h1>
              <p className="mt-2 max-w-2xl text-muted-foreground">
                Không cần đăng nhập. Nhập số điện thoại khách thuê để xem các hóa đơn còn nợ,
                kiểm tra chi tiết và thanh toán bằng mã QR.
              </p>
            </div>
          </div>
        </div>

        <Card className="border shadow-sm">
          <CardHeader>
            <CardTitle>Tra cứu theo số điện thoại</CardTitle>
            <CardDescription>
              Hệ thống sẽ hiển thị tất cả hóa đơn chưa thanh toán đang gắn với số điện thoại này.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form className="flex flex-col gap-3 sm:flex-row" onSubmit={handleSearch}>
              <div className="relative flex-1">
                <Phone className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                <Input
                  value={phoneInput}
                  onChange={(event) => setPhoneInput(event.target.value)}
                  placeholder="Ví dụ: 0901234567 hoặc +84 901 234 567"
                  className="h-12 pl-10"
                />
              </div>
              <Button type="submit" className="h-12 min-w-36">
                <Search className="mr-2 h-4 w-4" />
                {searchQuery.isLoading ? "Đang tra cứu" : "Tra cứu"}
              </Button>
            </form>
          </CardContent>
        </Card>

        {searchQuery.isLoading && (
          <Card>
            <CardContent className="pt-6 text-sm text-muted-foreground">
              Đang tra cứu hóa đơn...
            </CardContent>
          </Card>
        )}

        {searchQuery.error instanceof Error && (
          <Card className="border-red-200 bg-red-50">
            <CardContent className="pt-6 text-sm text-red-700">
              {searchQuery.error.message}
            </CardContent>
          </Card>
        )}

        {searchQuery.data && (
          <>
            <div className="grid gap-4 md:grid-cols-3">
              <Card>
                <CardHeader className="pb-2">
                  <CardDescription>Số điện thoại tra cứu</CardDescription>
                  <CardTitle className="text-xl">{searchQuery.data.phone}</CardTitle>
                </CardHeader>
              </Card>
              <Card>
                <CardHeader className="pb-2">
                  <CardDescription>Số hóa đơn chưa thanh toán</CardDescription>
                  <CardTitle className="text-xl">{searchQuery.data.total_unpaid_bills}</CardTitle>
                </CardHeader>
              </Card>
              <Card>
                <CardHeader className="pb-2">
                  <CardDescription>Tổng số tiền cần thanh toán</CardDescription>
                  <CardTitle className="text-xl text-primary">
                    {formatCurrency(searchQuery.data.total_unpaid_amount)}
                  </CardTitle>
                </CardHeader>
              </Card>
            </div>

            {bills.length === 0 ? (
              <Card>
                <CardContent className="pt-6 text-sm text-muted-foreground">
                  Không tìm thấy hóa đơn chưa thanh toán cho số điện thoại này.
                </CardContent>
              </Card>
            ) : (
              <div className="grid gap-6 xl:grid-cols-[1.2fr,0.8fr]">
                <Card className="overflow-hidden">
                  <CardHeader>
                    <CardTitle>Danh sách hóa đơn cần thanh toán</CardTitle>
                    <CardDescription>
                      Chọn một hóa đơn để xem chi tiết hoặc mở mã QR thanh toán.
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="px-0 pb-0">
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead>Khách thuê</TableHead>
                          <TableHead>Phòng</TableHead>
                          <TableHead>Kỳ hóa đơn</TableHead>
                          <TableHead>Hạn thanh toán</TableHead>
                          <TableHead className="text-right">Tổng tiền</TableHead>
                          <TableHead className="text-right">Thao tác</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {bills.map((bill) => {
                          const isSelected = bill.bill_id === selectedBillId;
                          return (
                            <TableRow
                              key={bill.bill_id}
                              className={cn(isSelected && "bg-primary/5")}
                            >
                              <TableCell>
                                <div>
                                  <p className="font-medium">{bill.customer_name}</p>
                                  <p className="text-xs text-muted-foreground">
                                    Hóa đơn #{bill.bill_id}
                                  </p>
                                </div>
                              </TableCell>
                              <TableCell>{bill.room_number}</TableCell>
                              <TableCell>
                                {String(bill.month).padStart(2, "0")}/{bill.year}
                              </TableCell>
                              <TableCell>{formatDate(bill.due_date)}</TableCell>
                              <TableCell className="text-right font-semibold">
                                {formatCurrency(bill.total_amount)}
                              </TableCell>
                              <TableCell className="text-right">
                                <div className="flex justify-end gap-2">
                                  <Button
                                    type="button"
                                    variant={isSelected && activePanel === "detail" ? "default" : "outline"}
                                    size="sm"
                                    onClick={() => {
                                      setSelectedBillId(bill.bill_id);
                                      setActivePanel("detail");
                                    }}
                                  >
                                    <Eye className="mr-2 h-4 w-4" />
                                    Chi tiết
                                  </Button>
                                  <Button
                                    type="button"
                                    variant={isSelected && activePanel === "qr" ? "default" : "outline"}
                                    size="sm"
                                    onClick={() => {
                                      setSelectedBillId(bill.bill_id);
                                      setActivePanel("qr");
                                    }}
                                  >
                                    <QrCode className="mr-2 h-4 w-4" />
                                    QR
                                  </Button>
                                </div>
                              </TableCell>
                            </TableRow>
                          );
                        })}
                      </TableBody>
                    </Table>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <CardTitle>
                      {selectedBill
                        ? `Hóa đơn tháng ${String(selectedBill.month).padStart(2, "0")}/${selectedBill.year}`
                        : "Chi tiết hóa đơn"}
                    </CardTitle>
                    <CardDescription>
                      {selectedBill
                        ? `${selectedBill.customer_name} · Phòng ${selectedBill.room_number}`
                        : "Chọn một hóa đơn trong danh sách để xem thông tin chi tiết."}
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-5">
                    {selectedBill ? (
                      <>
                        <div className="flex flex-wrap gap-2">
                          <Button
                            type="button"
                            variant={activePanel === "detail" ? "default" : "outline"}
                            size="sm"
                            onClick={() => setActivePanel("detail")}
                          >
                            Chi tiết hóa đơn
                          </Button>
                          <Button
                            type="button"
                            variant={activePanel === "qr" ? "default" : "outline"}
                            size="sm"
                            onClick={() => setActivePanel("qr")}
                          >
                            <QrCode className="mr-2 h-4 w-4" />
                            Thanh toán QR
                          </Button>
                        </div>

                        <Separator />

                        {activePanel === "detail" ? (
                          <BillDetailsSection
                            data={detailQuery.data}
                            error={detailQuery.error instanceof Error ? detailQuery.error : null}
                            isLoading={detailQuery.isLoading}
                          />
                        ) : (
                          <PaymentQrSection
                            bill={selectedBill}
                            data={qrQuery.data}
                            error={qrQuery.error instanceof Error ? qrQuery.error : null}
                            isLoading={qrQuery.isLoading}
                          />
                        )}
                      </>
                    ) : (
                      <p className="text-sm text-muted-foreground">
                        Chưa có hóa đơn nào được chọn.
                      </p>
                    )}
                  </CardContent>
                </Card>
              </div>
            )}
          </>
        )}
      </div>
    </main>
  );
}
