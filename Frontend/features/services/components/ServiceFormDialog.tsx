"use client";

import { useEffect } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";

import type {
  ServiceResponse,
  ServiceCreate,
  ServiceUpdate,
} from "@/features/services/types";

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

// ─── Zod schema ────────────────────────────────────────────────────────────────

const serviceSchema = z.object({
  service_name: z.string().min(1, "Tên dịch vụ không được để trống"),
  unit_price: z
    .string()
    .min(1, "Đơn giá không được để trống")
    .refine((v) => !isNaN(Number(v)) && Number(v) >= 0, {
      message: "Đơn giá phải là số không âm",
    }),
  unit: z.string().optional(),
  description: z.string().optional(),
});

type ServiceFormValues = z.infer<typeof serviceSchema>;

// ─── Props ──────────────────────────────────────────────────────────────────────

interface ServiceFormDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  editingService: ServiceResponse | null;
  onSubmit: (
    payload: ServiceCreate | { id: number; data: ServiceUpdate }
  ) => void;
  isPending: boolean;
}

// ─── Component ──────────────────────────────────────────────────────────────────

export function ServiceFormDialog({
  open,
  onOpenChange,
  editingService,
  onSubmit,
  isPending,
}: ServiceFormDialogProps) {
  const form = useForm<ServiceFormValues>({
    resolver: zodResolver(serviceSchema),
    defaultValues: {
      service_name: "",
      unit_price: "",
      unit: "",
      description: "",
    },
  });

  // Reset form whenever the dialog opens or editingService changes
  useEffect(() => {
    if (open) {
      if (editingService) {
        form.reset({
          service_name: editingService.service_name,
          unit_price: String(editingService.unit_price),
          unit: editingService.unit ?? "",
          description: editingService.description ?? "",
        });
      } else {
        form.reset({
          service_name: "",
          unit_price: "",
          unit: "",
          description: "",
        });
      }
    }
  }, [open, editingService, form]);

  const handleFormSubmit = (values: ServiceFormValues) => {
    const payload = {
      service_name: values.service_name,
      unit_price: Number(values.unit_price),
      ...(values.unit?.trim() ? { unit: values.unit.trim() } : {}),
      ...(values.description?.trim()
        ? { description: values.description.trim() }
        : {}),
    };

    if (editingService) {
      onSubmit({ id: editingService.service_id, data: payload });
    } else {
      onSubmit(payload as ServiceCreate);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="rounded-2xl sm:max-w-[440px]">
        <DialogHeader>
          <DialogTitle>
            {editingService ? "Chỉnh sửa dịch vụ" : "Thêm dịch vụ mới"}
          </DialogTitle>
        </DialogHeader>

        <Form {...form}>
          <form
            onSubmit={form.handleSubmit(handleFormSubmit)}
            className="space-y-4"
          >
            {/* Service name */}
            <FormField
              control={form.control}
              name="service_name"
              render={({ field }) => (
                <FormItem>
                  <FormLabel className="text-[13px] font-semibold">
                    Tên dịch vụ <span className="text-destructive">*</span>
                  </FormLabel>
                  <FormControl>
                    <Input placeholder="VD: Phí điện, Phí nước..." {...field} className="rounded-xl h-12 text-[15px] border-2" />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            {/* Unit price */}
            <FormField
              control={form.control}
              name="unit_price"
              render={({ field }) => (
                <FormItem>
                  <FormLabel className="text-[13px] font-semibold">
                    Đơn giá (VNĐ) <span className="text-destructive">*</span>
                  </FormLabel>
                  <FormControl>
                    <Input
                      type="number"
                      min={0}
                      placeholder="VD: 3500"
                      {...field} className="rounded-xl h-12 text-[15px] border-2" />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            {/* Unit */}
            <FormField
              control={form.control}
              name="unit"
              render={({ field }) => (
                <FormItem>
                  <FormLabel className="text-[13px] font-semibold">Đơn vị</FormLabel>
                  <FormControl>
                    <Input placeholder="VD: kWh, m³, tháng..." {...field} className="rounded-xl h-12 text-[15px] border-2" />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            {/* Description */}
            <FormField
              control={form.control}
              name="description"
              render={({ field }) => (
                <FormItem>
                  <FormLabel className="text-[13px] font-semibold">Mô tả</FormLabel>
                  <FormControl>
                    <Textarea
                      placeholder="Mô tả dịch vụ (không bắt buộc)"
                      rows={3}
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
                {isPending
                  ? "Đang lưu..."
                  : editingService
                  ? "Cập nhật"
                  : "Tạo dịch vụ"}
              </Button>
            </DialogFooter>
          </form>
        </Form>
      </DialogContent>
    </Dialog>
  );
}
