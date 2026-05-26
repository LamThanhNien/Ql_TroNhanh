"use client";

import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, FileDown, Info, TrendingUp } from "lucide-react";
import { toast } from "sonner";

import { taxApi, type TaxSummary } from "@/features/tax/api";
import { extractApiResponse } from "@/lib/api";

import { PageHeader } from "@/components/shared/PageHeader";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Select, SelectTrigger, SelectValue, SelectContent, SelectItem,
} from "@/components/ui/select";

function fmtMoney(n: number): string {
  return new Intl.NumberFormat("vi-VN").format(Math.round(n)) + " ₫";
}

const CURRENT_YEAR = new Date().getFullYear();
const YEARS = [CURRENT_YEAR, CURRENT_YEAR - 1, CURRENT_YEAR - 2];

function saveBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

export default function TaxDashboardPage() {
  const [year, setYear] = useState<number>(CURRENT_YEAR);
  const [quarter, setQuarter] = useState<string>("all");

  const params = useMemo(
    () => ({ year, quarter: quarter === "all" ? undefined : Number(quarter) }),
    [year, quarter]
  );

  const { data, isLoading } = useQuery({
    queryKey: ["tax", "summary", year, quarter],
    queryFn: () => taxApi.summary(params).then(extractApiResponse<TaxSummary>),
  });
  const summary: TaxSummary | null = (data?.data as TaxSummary) ?? null;

  const nearThreshold = summary && summary.progress_to_threshold >= 0.9 && !summary.above_threshold;

  const downloadPrimaryPdf = async () => {
    try {
      const res = await taxApi.downloadPrimary(params);
      const suffix = quarter === "all" ? String(year) : `${year}_Q${quarter}`;
      const form = (summary?.primary_form ?? "tax").replace("/", "_").replace("Đ", "D");
      saveBlob(res.data, `${form}_${suffix}.pdf`);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Không thể tải tờ khai");
    }
  };

  const downloadNonTaxable = async () => {
    try {
      const res = await taxApi.downloadNonTaxableCnkd(params);
      const suffix = quarter === "all" ? String(year) : `${year}_Q${quarter}`;
      saveBlob(res.data, `01_TKN_CNKD_${suffix}.pdf`);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Không thể tải tờ khai không phát sinh thuế");
    }
  };

  const downloadCsv = async () => {
    try {
      const res = await taxApi.downloadRevenueCsv({ year });
      saveBlob(res.data, `doanh_thu_${year}.csv`);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Không thể tải CSV doanh thu");
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <PageHeader
        title="Thuế cho thuê — VN 2026"
        description="Luật Thuế GTGT 48/2024 + Luật TNCN 2025 (hiệu lực 01/01/2026). Ngưỡng 500 triệu VND/năm."
      />

      <div className="flex flex-wrap gap-3 items-center">
        <Select value={String(year)} onValueChange={(v) => setYear(Number(v))}>
          <SelectTrigger className="w-[120px]">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {YEARS.map((y) => (
              <SelectItem key={y} value={String(y)}>{y}</SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Select value={quarter} onValueChange={setQuarter}>
          <SelectTrigger className="w-[150px]">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">Cả năm</SelectItem>
            <SelectItem value="1">Quý 1</SelectItem>
            <SelectItem value="2">Quý 2</SelectItem>
            <SelectItem value="3">Quý 3</SelectItem>
            <SelectItem value="4">Quý 4</SelectItem>
          </SelectContent>
        </Select>

        <div className="flex-1" />

        <Button variant="outline" onClick={downloadCsv}>
          <FileDown className="h-4 w-4 mr-2" /> CSV doanh thu
        </Button>
        <Button onClick={downloadPrimaryPdf} disabled={!summary}>
          <FileDown className="h-4 w-4 mr-2" /> Tờ khai {summary?.primary_form ?? ""}
          {summary?.suggested_kind === "SUPPLEMENT" ? " (tiếp theo)" : " (lần đầu)"}
        </Button>
        <Button variant="outline" onClick={downloadNonTaxable} disabled={!summary}>
          <FileDown className="h-4 w-4 mr-2" /> 01/TKN-CNKD
        </Button>
      </div>

      {!isLoading && summary && summary.is_first_declaration && (
        <Card className="border-blue-500/40 bg-blue-500/5">
          <CardContent className="p-4 flex gap-3 items-start">
            <Info className="h-5 w-5 text-blue-600 shrink-0 mt-0.5" />
            <div className="text-sm">
              <b>Tờ khai lần đầu.</b> Chủ trọ này chưa có thông tin "tờ khai lần đầu" trên hồ sơ.
              Sau khi nộp tờ khai gốc cho cơ quan thuế, vui lòng vào <b>Hồ sơ chủ trọ → Thuế</b> nhập
              "Số tờ khai lần đầu" + "Ngày khai lần đầu" để các kỳ tiếp theo tự đánh dấu là
              <i> tờ khai tiếp theo</i> với reference đầy đủ.
            </div>
          </CardContent>
        </Card>
      )}

      {!isLoading && summary && !summary.is_first_declaration && (
        <Card className="border-emerald-500/40 bg-emerald-500/5">
          <CardContent className="p-4 flex gap-3 items-start">
            <Info className="h-5 w-5 text-emerald-600 shrink-0 mt-0.5" />
            <div className="text-sm">
              <b>Tờ khai tiếp theo.</b> Chủ trọ đã khai lần đầu — số <code>{summary.first_declaration_no}</code>,
              ngày <code>{summary.first_declaration_date}</code>. PDF sẽ tự điền 2 trường tham chiếu này.
            </div>
          </CardContent>
        </Card>
      )}

      {isLoading && <Skeleton className="h-96 rounded-xl" />}

      {!isLoading && summary && (
        <>
          {nearThreshold && (
            <Card className="border-amber-500/40 bg-amber-500/5">
              <CardContent className="p-4 flex gap-3 items-start">
                <AlertTriangle className="h-5 w-5 text-amber-600 flex-shrink-0 mt-0.5" />
                <div className="text-sm">
                  <p className="font-semibold">Sắp cán ngưỡng 500 triệu</p>
                  <p className="text-muted-foreground mt-1">
                    Doanh thu năm nay đã đạt {(summary.progress_to_threshold * 100).toFixed(1)}% ngưỡng miễn thuế.
                    Chuẩn bị kê khai GTGT + TNCN khi vượt.
                  </p>
                </div>
              </CardContent>
            </Card>
          )}

          {summary.above_threshold && (
            <Card className="border-destructive/40 bg-destructive/5">
              <CardContent className="p-4 flex gap-3 items-start">
                <TrendingUp className="h-5 w-5 text-destructive flex-shrink-0 mt-0.5" />
                <div className="text-sm">
                  <p className="font-semibold">Đã vượt ngưỡng miễn thuế</p>
                  <p className="text-muted-foreground mt-1">
                    Phải kê khai và nộp GTGT {(summary.vat_rate * 100).toFixed(0)}% + TNCN {(summary.pit_rate * 100).toFixed(0)}% theo Luật GTGT 48/2024 + Luật TNCN 2025.
                  </p>
                </div>
              </CardContent>
            </Card>
          )}

          {/* Summary cards */}
          <Card>
            <CardContent className="p-4 text-sm">
              <p className="text-xs text-muted-foreground">Mã ngành và mẫu tờ khai</p>
              <p className="font-semibold mt-1">{summary.business_name}</p>
              <p className="text-muted-foreground mt-1">
                Mẫu chính: {summary.primary_form}
                {summary.appendix_forms.length > 0 ? ` · Phụ lục: ${summary.appendix_forms.join(", ")}` : ""}
              </p>
            </CardContent>
          </Card>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <Card>
              <CardContent className="p-4">
                <p className="text-xs text-muted-foreground">Doanh thu kỳ</p>
                <p className="text-xl font-bold mt-1">{fmtMoney(summary.revenue_subtotal)}</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4">
                <p className="text-xs text-muted-foreground">Thuế GTGT ({(summary.vat_rate * 100).toFixed(0)}%)</p>
                <p className="text-xl font-bold mt-1">{fmtMoney(summary.vat_owed)}</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4">
                <p className="text-xs text-muted-foreground">Thuế TNCN ({(summary.pit_rate * 100).toFixed(0)}% phần vượt)</p>
                <p className="text-xl font-bold mt-1">{fmtMoney(summary.pit_owed)}</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4">
                <p className="text-xs text-muted-foreground">Tổng thuế phải nộp</p>
                <p className="text-xl font-bold mt-1 text-primary">{fmtMoney(summary.total_tax_owed)}</p>
              </CardContent>
            </Card>
          </div>

          {/* Progress */}
          <Card>
            <CardContent className="p-5 space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-sm font-semibold">
                  Tiến độ so với ngưỡng miễn thuế {fmtMoney(summary.threshold)}
                </span>
                <Badge variant={summary.above_threshold ? "destructive" : "secondary"}>
                  {(summary.progress_to_threshold * 100).toFixed(1)}%
                </Badge>
              </div>
              <div className="h-3 w-full rounded-full bg-muted overflow-hidden">
                <div
                  className={`h-full transition-all ${summary.above_threshold ? "bg-destructive" : summary.progress_to_threshold >= 0.9 ? "bg-amber-500" : "bg-primary"}`}
                  style={{ width: `${Math.min(100, summary.progress_to_threshold * 100)}%` }}
                />
              </div>
            </CardContent>
          </Card>

          {/* Contracts table */}
          <Card>
            <CardContent className="p-0">
              <div className="p-4 border-b">
                <p className="font-semibold text-sm">Chi tiết theo hợp đồng</p>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead className="bg-muted/50">
                    <tr className="text-left">
                      <th className="px-4 py-2 font-medium text-xs">HĐ</th>
                      <th className="px-4 py-2 font-medium text-xs">Phòng</th>
                      <th className="px-4 py-2 font-medium text-xs">Khách thuê</th>
                      <th className="px-4 py-2 font-medium text-xs text-right">Doanh thu</th>
                      <th className="px-4 py-2 font-medium text-xs text-right">VAT p/t</th>
                      <th className="px-4 py-2 font-medium text-xs text-right">Đã thu</th>
                    </tr>
                  </thead>
                  <tbody>
                    {summary.contracts.length === 0 && (
                      <tr>
                        <td colSpan={6} className="text-center text-muted-foreground py-8 text-xs">
                          Chưa có doanh thu trong kỳ này
                        </td>
                      </tr>
                    )}
                    {summary.contracts.map((c) => (
                      <tr key={c.contract_id} className="border-t">
                        <td className="px-4 py-2">#{c.contract_id}</td>
                        <td className="px-4 py-2">{c.room_number}</td>
                        <td className="px-4 py-2">{c.customer_name || "—"}</td>
                        <td className="px-4 py-2 text-right">{fmtMoney(c.subtotal)}</td>
                        <td className="px-4 py-2 text-right">{fmtMoney(c.vat_passthrough)}</td>
                        <td className="px-4 py-2 text-right">{fmtMoney(c.paid_amount)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-4 flex gap-3 items-start text-xs text-muted-foreground">
              <Info className="h-4 w-4 flex-shrink-0 mt-0.5" />
              <div>
                <p className="font-semibold text-foreground mb-1">Cơ sở pháp lý</p>
                <p>
                  {summary.law_reference}. Hệ thống chọn mẫu theo mã ngành đã đăng ký với chi cục thuế:
                </p>
                <ul className="list-disc ml-4 mt-1 space-y-0.5">
                  <li>55203 / 5520 / 5590 dùng 01/CNKD (hộ kinh doanh lưu trú, nhà trọ)</li>
                  <li>01/TKN-CNKD dùng khi kê khai không phát sinh thuế hoặc doanh thu chưa vượt ngưỡng</li>
                </ul>
              </div>
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}
