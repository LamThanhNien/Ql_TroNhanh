"use client";

import { useState } from "react";
import { toast } from "sonner";

import { useCreatePayment } from "@/features/payments/hooks";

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
import { Textarea } from "@/components/ui/textarea";

const PAYMENT_METHODS = [
  { value: "Tiền mặt", label: "Tiền mặt" },
] as const;

interface PaymentFormDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onSuccess?: () => void;
}

export function PaymentFormDialog({
  open,
  onOpenChange,
  onSuccess,
}: PaymentFormDialogProps) {
  const [billId, setBillId] = useState<string>("");
  const [amountPaid, setAmountPaid] = useState<string>("");
  const [paymentMethod, setPaymentMethod] = useState<string>("Tiền mặt");
  const [note, setNote] = useState<string>("");

  const createMutation = useCreatePayment();

  const resetForm = () => {
    setBillId("");
    setAmountPaid("");
    setPaymentMethod("Tiền mặt");
    setNote("");
  };

  const handleCreate = () => {
    if (!billId.trim() || isNaN(Number(billId)) || Number(billId) <= 0) {
      toast.error("Vui lòng nhập mã hóa đơn hợp lệ");
      return;
    }

    if (
      !amountPaid.trim() ||
      isNaN(Number(amountPaid)) ||
      Number(amountPaid) <= 0
    ) {
      toast.error("Vui lòng nhập số tiền hợp lệ");
      return;
    }

    createMutation.mutate(
      {
        bill_id: Number(billId),
        amount_paid: Number(amountPaid),
        ...(paymentMethod ? { payment_method: paymentMethod } : {}),
        ...(note.trim() ? { note: note.trim() } : {}),
      },
      {
        onSuccess: () => {
          toast.success("Ghi nhận thanh toán thành công");
          onOpenChange(false);
          resetForm();
          onSuccess?.();
        },
        onError: (err: Error) => {
          toast.error(err.message ?? "Ghi nhận thanh toán thất bại");
        },
      }
    );
  };

  const handleOpenChange = (nextOpen: boolean) => {
    onOpenChange(nextOpen);
    if (!nextOpen) resetForm();
  };

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogContent className="rounded-2xl sm:max-w-[440px]">
        <DialogHeader>
          <DialogTitle>Ghi nhận thanh toán mới</DialogTitle>
        </DialogHeader>
        <div className="space-y-4 py-2">
          <div className="space-y-2">
            <Label htmlFor="bill-id" className="text-[13px] font-semibold">
              Mã hóa đơn <span className="text-destructive">*</span>
            </Label>
            <Input
              id="bill-id"
              type="number"
              min={1}
              placeholder="Nhập mã hóa đơn"
              value={billId}
              onChange={(e) => setBillId(e.target.value)}
              className="rounded-xl h-12 text-[15px] border-2"
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="amount-paid" className="text-[13px] font-semibold">
              Số tiền thanh toán (VNĐ) <span className="text-destructive">*</span>
            </Label>
            <Input
              id="amount-paid"
              type="number"
              min={0}
              placeholder="VD: 3000000"
              value={amountPaid}
              onChange={(e) => setAmountPaid(e.target.value)}
              className="rounded-xl h-12 text-[15px] border-2"
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="payment-method" className="text-[13px] font-semibold">
              Phương thức thanh toán
            </Label>
            <Select value={paymentMethod} onValueChange={setPaymentMethod}>
              <SelectTrigger id="payment-method" className="rounded-xl h-12 text-[15px]">
                <SelectValue placeholder="Chọn phương thức" />
              </SelectTrigger>
              <SelectContent>
                {PAYMENT_METHODS.map((method) => (
                  <SelectItem key={method.value} value={method.value}>
                    {method.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <div className="space-y-2">
            <Label htmlFor="note" className="text-[13px] font-semibold">
              Ghi chú
            </Label>
            <Textarea
              id="note"
              placeholder="Ghi chú thêm (không bắt buộc)"
              value={note}
              onChange={(e) => setNote(e.target.value)}
              rows={3}
              className="rounded-xl text-[15px] border-2"
            />
          </div>
        </div>
        <DialogFooter>
          <Button
            variant="outline"
            onClick={() => {
              onOpenChange(false);
              resetForm();
            }}
            disabled={createMutation.isPending}
            className="rounded-xl h-11 text-[15px] font-semibold btn-press"
          >
            Hủy
          </Button>
          <Button
            onClick={handleCreate}
            disabled={createMutation.isPending}
            className="rounded-xl h-11 text-[15px] font-semibold btn-press"
          >
            {createMutation.isPending ? "Đang lưu..." : "Ghi nhận thanh toán"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
