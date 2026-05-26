"use client";

import { useEffect } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";

import type { ContractResponse } from "@/features/contracts/types";

import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from "@/components/ui/dialog";
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from "@/components/ui/form";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";

// ─── Schema ───────────────────────────────────────────────────────────────────

const renewSchema = z.object({
  new_end_date: z.string().min(1, "Ngày kết thúc mới không được để trống"),
  new_price: z.string().optional(),
  note: z.string().optional(),
});

type RenewFormValues = z.infer<typeof renewSchema>;

// ─── Props ────────────────────────────────────────────────────────────────────

interface RenewDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  contract: ContractResponse | null;
  onSubmit: (values: {
    new_end_date: string;
    new_price?: number;
    note?: string;
  }) => void;
  isPending?: boolean;
}

// ─── Component ────────────────────────────────────────────────────────────────

export function RenewDialog({
  open,
  onOpenChange,
  contract,
  onSubmit,
  isPending = false,
}: RenewDialogProps) {
  const form = useForm<RenewFormValues>({
    resolver: zodResolver(renewSchema),
    defaultValues: {
      new_end_date: "",
      new_price: "",
      note: "",
    },
  });

  useEffect(() => {
    if (open) {
      form.reset({ new_end_date: "", new_price: "", note: "" });
    }
  }, [open, form]);

  const handleSubmit = (values: RenewFormValues) => {
    onSubmit({
      new_end_date: values.new_end_date,
      ...(values.new_price?.trim()
        ? { new_price: Number(values.new_price) }
        : {}),
      ...(values.note?.trim() ? { note: values.note.trim() } : {}),
    });
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="rounded-2xl sm:max-w-[420px]">
        <DialogHeader>
          <DialogTitle>
            Gia hạn hợp đồng #{contract?.contract_id}
          </DialogTitle>
        </DialogHeader>
        <Form {...form}>
          <form
            onSubmit={form.handleSubmit(handleSubmit)}
            className="space-y-4"
          >
            {/* New end date */}
            <FormField
              control={form.control}
              name="new_end_date"
              render={({ field }) => (
                <FormItem>
                  <FormLabel className="text-[13px] font-semibold">
                    Ngày kết thúc mới{" "}
                    <span className="text-destructive">*</span>
                  </FormLabel>
                  <FormControl>
                    <Input type="date" {...field} className="rounded-xl h-12 text-[15px] border-2" />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            {/* New price */}
            <FormField
              control={form.control}
              name="new_price"
              render={({ field }) => (
                <FormItem>
                  <FormLabel className="text-[13px] font-semibold">Giá thuê mới (VNĐ)</FormLabel>
                  <FormControl>
                    <Input
                      type="number"
                      min={0}
                      placeholder="Để trống nếu không thay đổi"
                      {...field} className="rounded-xl h-12 text-[15px] border-2" />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            {/* Note */}
            <FormField
              control={form.control}
              name="note"
              render={({ field }) => (
                <FormItem>
                  <FormLabel className="text-[13px] font-semibold">Ghi chú</FormLabel>
                  <FormControl>
                    <Textarea
                      rows={2}
                      placeholder="Ghi chú gia hạn..."
                      {...field} className="rounded-xl text-[15px] border-2" />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            <DialogFooter className="pt-2">
              <Button
                type="button"
                variant="outline"
                onClick={() => onOpenChange(false)}
                disabled={isPending}
               className="rounded-xl h-11 text-[15px] font-semibold btn-press">
                Hủy
              </Button>
              <Button type="submit" disabled={isPending} className="rounded-xl h-11 text-[15px] font-semibold btn-press">
                {isPending ? "Đang gia hạn..." : "Gia hạn"}
              </Button>
            </DialogFooter>
          </form>
        </Form>
      </DialogContent>
    </Dialog>
  );
}
