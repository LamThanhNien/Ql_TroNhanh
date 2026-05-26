"use client";

import { useEffect } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";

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
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";

// ─── Zod schema ────────────────────────────────────────────────────────────────

const broadcastSchema = z.object({
  title: z.string().min(1, "Tiêu đề không được để trống"),
  content: z.string().min(1, "Nội dung không được để trống"),
  target: z.enum(["all_tenants", "all_users"]),
});

export type BroadcastFormValues = z.infer<typeof broadcastSchema>;

// ─── Props ─────────────────────────────────────────────────────────────────────

interface BroadcastDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onSubmit: (values: BroadcastFormValues) => void;
  isPending: boolean;
}

// ─── Component ─────────────────────────────────────────────────────────────────

export function BroadcastDialog({
  open,
  onOpenChange,
  onSubmit,
  isPending,
}: BroadcastDialogProps) {
  const form = useForm<BroadcastFormValues>({
    resolver: zodResolver(broadcastSchema),
    defaultValues: { title: "", content: "", target: "all_tenants" },
  });

  // Reset form when dialog opens
  useEffect(() => {
    if (open) {
      form.reset({ title: "", content: "", target: "all_tenants" });
    }
  }, [open, form]);

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="rounded-2xl sm:max-w-[480px]">
        <DialogHeader>
          <DialogTitle>Gửi thông báo hàng loạt</DialogTitle>
        </DialogHeader>

        <Form {...form}>
          <form
            onSubmit={form.handleSubmit(onSubmit)}
            className="space-y-4"
          >
            <FormField
              control={form.control}
              name="target"
              render={({ field }) => (
                <FormItem>
                  <FormLabel className="text-[13px] font-semibold">
                    Đối tượng nhận <span className="text-destructive">*</span>
                  </FormLabel>
                  <Select
                    value={field.value}
                    onValueChange={field.onChange}
                  >
                    <FormControl>
                      <SelectTrigger className="rounded-xl h-12 text-[15px]">
                        <SelectValue placeholder="Chọn đối tượng" />
                      </SelectTrigger>
                    </FormControl>
                    <SelectContent>
                      <SelectItem value="all_tenants">
                        Tất cả khách thuê
                      </SelectItem>
                      <SelectItem value="all_users">
                        Tất cả người dùng
                      </SelectItem>
                    </SelectContent>
                  </Select>
                  <FormMessage />
                </FormItem>
              )}
            />

            <FormField
              control={form.control}
              name="title"
              render={({ field }) => (
                <FormItem>
                  <FormLabel className="text-[13px] font-semibold">
                    Tiêu đề <span className="text-destructive">*</span>
                  </FormLabel>
                  <FormControl>
                    <Input placeholder="Nhập tiêu đề thông báo" {...field} className="rounded-xl h-12 text-[15px] border-2" />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            <FormField
              control={form.control}
              name="content"
              render={({ field }) => (
                <FormItem>
                  <FormLabel className="text-[13px] font-semibold">
                    Nội dung <span className="text-destructive">*</span>
                  </FormLabel>
                  <FormControl>
                    <Textarea
                      placeholder="Nhập nội dung thông báo..."
                      rows={4}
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
                {isPending ? "Đang gửi..." : "Gửi hàng loạt"}
              </Button>
            </DialogFooter>
          </form>
        </Form>
      </DialogContent>
    </Dialog>
  );
}
