"use client";

import { useState } from "react";
import { toast } from "sonner";
import { FileText, FileSpreadsheet } from "lucide-react";

import { billsApi } from "@/features/bills/api";

import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

type Scope = "month" | "quarter" | "year";
type Format = "pdf" | "csv";

interface BulkExportDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

const MONTHS = Array.from({ length: 12 }, (_, i) => ({
  value: String(i + 1),
  label: `Tháng ${i + 1}`,
}));

const QUARTERS = [
  { value: "1", label: "Quý 1 (T1–T3)" },
  { value: "2", label: "Quý 2 (T4–T6)" },
  { value: "3", label: "Quý 3 (T7–T9)" },
  { value: "4", label: "Quý 4 (T10–T12)" },
];

export function BulkExportDialog({ open, onOpenChange }: BulkExportDialogProps) {
  const now = new Date();
  const [format, setFormat] = useState<Format>("pdf");
  const [scope, setScope] = useState<Scope>("month");
  const [year, setYear] = useState<string>(String(now.getFullYear()));
  const [month, setMonth] = useState<string>(String(now.getMonth() + 1));
  const [quarter, setQuarter] = useState<string>(String(Math.floor(now.getMonth() / 3) + 1));
  const [loading, setLoading] = useState(false);

  const handleExport = async () => {
    const y = Number(year);
    if (!y || y < 2000 || y > 2100) {
      toast.error("Năm không hợp lệ");
      return;
    }
    const params: {
      format: Format;
      scope: Scope;
      year: number;
      month?: number;
      quarter?: number;
    } = { format, scope, year: y };

    if (scope === "month") {
      const m = Number(month);
      if (!m || m < 1 || m > 12) return toast.error("Tháng không hợp lệ");
      params.month = m;
    } else if (scope === "quarter") {
      params.quarter = Number(quarter);
    }

    setLoading(true);
    try {
      const res = await billsApi.exportBulk(params);
      const blob = res.data as Blob;
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      const suffix = [
        scope,
        y,
        scope === "month" ? String(params.month).padStart(2, "0") : "",
        scope === "quarter" ? `Q${params.quarter}` : "",
      ].filter(Boolean).join("-");
      a.href = url;
      a.download = `hoa-don-${suffix}.${format}`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      toast.success(`Đã xuất ${format.toUpperCase()}`);
      onOpenChange(false);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Xuất hóa đơn thất bại");
    } finally {
      setLoading(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Xuất hóa đơn hàng loạt</DialogTitle>
          <DialogDescription>
            Chọn phạm vi thời gian và định dạng tệp xuất.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 py-2">
          <div className="space-y-2">
            <Label>Định dạng</Label>
            <div className="grid grid-cols-2 gap-2">
              <Button
                type="button"
                variant={format === "pdf" ? "default" : "outline"}
                onClick={() => setFormat("pdf")}
                className="rounded-xl h-11"
              >
                <FileText className="mr-2 h-4 w-4" />
                PDF
              </Button>
              <Button
                type="button"
                variant={format === "csv" ? "default" : "outline"}
                onClick={() => setFormat("csv")}
                className="rounded-xl h-11"
              >
                <FileSpreadsheet className="mr-2 h-4 w-4" />
                CSV
              </Button>
            </div>
          </div>

          <div className="space-y-2">
            <Label htmlFor="bulk-scope">Phạm vi</Label>
            <Select value={scope} onValueChange={(v) => setScope(v as Scope)}>
              <SelectTrigger id="bulk-scope" className="rounded-xl h-11">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="month">Theo tháng</SelectItem>
                <SelectItem value="quarter">Theo quý</SelectItem>
                <SelectItem value="year">Theo năm</SelectItem>
              </SelectContent>
            </Select>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-2">
              <Label htmlFor="bulk-year">Năm</Label>
              <Input
                id="bulk-year"
                type="number"
                min={2000}
                max={2100}
                value={year}
                onChange={(e) => setYear(e.target.value)}
                className="rounded-xl h-11"
              />
            </div>

            {scope === "month" && (
              <div className="space-y-2">
                <Label htmlFor="bulk-month">Tháng</Label>
                <Select value={month} onValueChange={setMonth}>
                  <SelectTrigger id="bulk-month" className="rounded-xl h-11">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {MONTHS.map((m) => (
                      <SelectItem key={m.value} value={m.value}>{m.label}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            )}

            {scope === "quarter" && (
              <div className="space-y-2">
                <Label htmlFor="bulk-quarter">Quý</Label>
                <Select value={quarter} onValueChange={setQuarter}>
                  <SelectTrigger id="bulk-quarter" className="rounded-xl h-11">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {QUARTERS.map((q) => (
                      <SelectItem key={q.value} value={q.value}>{q.label}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            )}

          </div>
        </div>

        <DialogFooter>
          <Button
            variant="outline"
            onClick={() => onOpenChange(false)}
            disabled={loading}
            className="rounded-xl h-11"
          >
            Hủy
          </Button>
          <Button onClick={handleExport} disabled={loading} className="rounded-xl h-11">
            {loading ? "Đang xuất..." : "Xuất"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
