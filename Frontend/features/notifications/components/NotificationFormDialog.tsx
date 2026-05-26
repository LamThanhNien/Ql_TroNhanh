"use client";

import { useEffect, useMemo, useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Search, User } from "lucide-react";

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
import { ScrollArea } from "@/components/ui/scroll-area";
import { cn } from "@/lib/utils";

import type { CustomerResponse } from "@/features/customers/types";

// ─── Zod schema ────────────────────────────────────────────────────────────────

const sendSchema = z.object({
  receiver_id: z
    .string()
    .min(1, "Vui lòng chọn người nhận")
    .refine((v) => !isNaN(Number(v)) && Number(v) > 0, {
      message: "Người nhận không hợp lệ",
    }),
  title: z.string().min(1, "Tiêu đề không được để trống"),
  content: z.string().min(1, "Nội dung không được để trống"),
});

export type SendFormValues = z.infer<typeof sendSchema>;

// ─── Picker entry ──────────────────────────────────────────────────────────────

export interface NotifRecipient {
  account_id: number;
  full_name: string;
  phone?: string | null;
  room_number?: string | null;
}

// ─── Props ─────────────────────────────────────────────────────────────────────

interface NotificationFormDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onSubmit: (values: SendFormValues) => void;
  isPending: boolean;
  /** Customers with linked accounts. Only these can receive notifications. */
  recipients: NotifRecipient[];
  recipientsLoading?: boolean;
}

// ─── Component ─────────────────────────────────────────────────────────────────

export function NotificationFormDialog({
  open,
  onOpenChange,
  onSubmit,
  isPending,
  recipients,
  recipientsLoading = false,
}: NotificationFormDialogProps) {
  const form = useForm<SendFormValues>({
    resolver: zodResolver(sendSchema),
    defaultValues: { receiver_id: "", title: "", content: "" },
  });

  const [search, setSearch] = useState("");

  useEffect(() => {
    if (open) {
      form.reset({ receiver_id: "", title: "", content: "" });
      setSearch("");
    }
  }, [open, form]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return recipients;
    return recipients.filter((r) =>
      [r.full_name, r.phone ?? "", r.room_number ?? ""]
        .join(" ")
        .toLowerCase()
        .includes(q)
    );
  }, [recipients, search]);

  const selectedId = form.watch("receiver_id");

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="rounded-2xl sm:max-w-[520px]">
        <DialogHeader>
          <DialogTitle>Gửi thông báo</DialogTitle>
        </DialogHeader>

        <Form {...form}>
          <form
            onSubmit={form.handleSubmit(onSubmit)}
            className="space-y-4"
          >
            <FormField
              control={form.control}
              name="receiver_id"
              render={({ field }) => (
                <FormItem>
                  <FormLabel className="text-[13px] font-semibold">
                    Người nhận <span className="text-destructive">*</span>
                  </FormLabel>

                  <div className="relative">
                    <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                    <Input
                      placeholder="Tìm tên, SĐT, phòng..."
                      value={search}
                      onChange={(e) => setSearch(e.target.value)}
                      className="rounded-xl h-11 text-[14px] border-2 pl-9"
                    />
                  </div>

                  <FormControl>
                    <input type="hidden" {...field} />
                  </FormControl>

                  <ScrollArea className="h-[200px] rounded-xl border-2">
                    <div className="p-1 space-y-1">
                      {recipientsLoading && (
                        <p className="px-3 py-6 text-center text-[13px] text-muted-foreground">
                          Đang tải danh sách...
                        </p>
                      )}
                      {!recipientsLoading && filtered.length === 0 && (
                        <p className="px-3 py-6 text-center text-[13px] text-muted-foreground">
                          {recipients.length === 0
                            ? "Chưa có khách thuê có tài khoản"
                            : "Không tìm thấy khách phù hợp"}
                        </p>
                      )}
                      {filtered.map((r) => {
                        const value = String(r.account_id);
                        const active = selectedId === value;
                        return (
                          <button
                            type="button"
                            key={r.account_id}
                            onClick={() => field.onChange(value)}
                            className={cn(
                              "flex w-full items-center gap-3 rounded-lg px-3 py-2 text-left transition-colors",
                              active
                                ? "bg-primary/10 ring-1 ring-primary"
                                : "hover:bg-muted"
                            )}
                          >
                            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-muted">
                              <User className="h-4 w-4 text-muted-foreground" />
                            </div>
                            <div className="min-w-0 flex-1">
                              <p className="truncate text-[14px] font-medium">
                                {r.full_name}
                              </p>
                              <p className="truncate text-[12px] text-muted-foreground">
                                {r.phone || "—"}
                                {r.room_number ? ` · Phòng ${r.room_number}` : ""}
                              </p>
                            </div>
                            {active && (
                              <span className="shrink-0 text-[11px] font-semibold uppercase text-primary">
                                Đã chọn
                              </span>
                            )}
                          </button>
                        );
                      })}
                    </div>
                  </ScrollArea>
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
                {isPending ? "Đang gửi..." : "Gửi thông báo"}
              </Button>
            </DialogFooter>
          </form>
        </Form>
      </DialogContent>
    </Dialog>
  );
}

// Re-export type alias to keep imports stable.
export type { CustomerResponse };
