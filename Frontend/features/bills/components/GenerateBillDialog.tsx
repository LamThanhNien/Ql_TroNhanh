"use client";

import { useState } from "react";
import { toast } from "sonner";

import { useGenerateBills } from "@/features/bills/hooks";

import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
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

// ─── Constants ───────────────────────────────────────────────────────────────

const MONTH_OPTIONS = Array.from({ length: 12 }, (_, i) => ({
  value: String(i + 1),
  label: `Tháng ${i + 1}`,
}));

const CURRENT_YEAR = new Date().getFullYear();
const CURRENT_MONTH = new Date().getMonth() + 1;

// ─── Props ───────────────────────────────────────────────────────────────────

interface GenerateBillDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onSuccess?: () => void;
}

// ─── Component ───────────────────────────────────────────────────────────────

export function GenerateBillDialog({
  open,
  onOpenChange,
  onSuccess,
}: GenerateBillDialogProps) {
  const [genMonth, setGenMonth] = useState<string>(String(CURRENT_MONTH));
  const [genYear, setGenYear] = useState<string>(String(CURRENT_YEAR));

  const generateMutation = useGenerateBills();

  const handleGenerate = () => {
    if (!genMonth || !genYear) {
      toast.error("Vui lòng nhập tháng và năm");
      return;
    }
    generateMutation.mutate(
      { month: Number(genMonth), year: Number(genYear) },
      {
        onSuccess: (generated) => {
          const count = Array.isArray(generated) ? generated.length : 0;
          if (count === 0) {
            toast.warning("Không có hợp đồng đang hoạt động để tạo hóa đơn");
          } else {
            toast.success(`Đã tạo ${count} hóa đơn thành công`);
          }
          onOpenChange(false);
          onSuccess?.();
        },
        onError: (err: Error) => {
          toast.error(err.message ?? "Tạo hóa đơn thất bại");
        },
      }
    );
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="rounded-2xl sm:max-w-[400px]">
        <DialogHeader>
          <DialogTitle>Tạo hóa đơn hàng tháng</DialogTitle>
        </DialogHeader>
        <div className="space-y-4 py-2">
          <div className="space-y-2">
            <Label htmlFor="gen-month" className="text-[13px] font-semibold">Tháng</Label>
            <Select value={genMonth} onValueChange={setGenMonth}>
              <SelectTrigger id="gen-month" className="rounded-xl h-12 text-[15px]">
                <SelectValue placeholder="Chọn tháng" />
              </SelectTrigger>
              <SelectContent>
                {MONTH_OPTIONS.map((opt) => (
                  <SelectItem key={opt.value} value={opt.value}>
                    {opt.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div className="space-y-2">
            <Label htmlFor="gen-year" className="text-[13px] font-semibold">Năm</Label>
            <Input
              id="gen-year"
              type="number"
              min={2020}
              max={2100}
              value={genYear}
              onChange={(e) => setGenYear(e.target.value)}
              placeholder="VD: 2025" className="rounded-xl h-12 text-[15px] border-2" />
          </div>
        </div>
        <DialogFooter>
          <Button
            variant="outline"
            onClick={() => onOpenChange(false)}
            disabled={generateMutation.isPending}
           className="rounded-xl h-11 text-[15px] font-semibold btn-press">
            Hủy
          </Button>
          <Button
            onClick={handleGenerate}
            disabled={generateMutation.isPending}
           className="rounded-xl h-11 text-[15px] font-semibold btn-press">
            {generateMutation.isPending ? "Đang tạo..." : "Tạo hóa đơn"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
