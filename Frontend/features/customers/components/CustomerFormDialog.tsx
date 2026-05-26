"use client";

import { useEffect } from "react";
import { Controller, useForm, useWatch } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";

import type { CccdQrData } from "@/lib/cccd-qr";
import type { CustomerResponse } from "@/features/customers/types";
import type { RoomResponse } from "@/features/rooms/types";

import { CccdQrScanner } from "@/components/shared/CccdQrScanner";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from "@/components/ui/form";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";

function toInputDate(date: Date) {
  const timezoneOffset = date.getTimezoneOffset() * 60 * 1000;
  return new Date(date.getTime() - timezoneOffset).toISOString().slice(0, 10);
}

function getDefaultContractDates() {
  const start = new Date();
  const end = new Date(start);
  end.setMonth(end.getMonth() + 1);
  return {
    start_date: toInputDate(start),
    end_date: toInputDate(end),
  };
}

export const customerSchema = z
  .object({
    full_name: z.string().min(1, "Họ tên không được để trống"),
    phone: z.string().optional(),
    email: z
      .string()
      .optional()
      .refine(
        (value) => !value || value === "" || /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value),
        { message: "Email không hợp lệ" },
      ),
    cccd: z.string().optional(),
    date_of_birth: z.string().optional(),
    gender: z.string().optional(),
    place_of_origin: z.string().optional(),
    permanent_address: z.string().optional(),
    auto_contract: z.boolean().optional(),
    contract: z
      .object({
        room_id: z.string().optional(),
        start_date: z.string().optional(),
        end_date: z.string().optional(),
        deposit: z.string().optional(),
      })
      .optional(),
  })
  .superRefine((data, ctx) => {
    if (!data.auto_contract) return;
    if (!data.contract?.room_id) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ["contract", "room_id"],
        message: "Vui lòng chọn phòng",
      });
    }
    if (!data.contract?.start_date) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ["contract", "start_date"],
        message: "Ngày bắt đầu không được để trống",
      });
    }
    if (!data.contract?.end_date) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ["contract", "end_date"],
        message: "Ngày kết thúc không được để trống",
      });
    }
    if (
      data.contract?.start_date &&
      data.contract?.end_date &&
      new Date(data.contract.end_date) <= new Date(data.contract.start_date)
    ) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ["contract", "end_date"],
        message: "Ngày kết thúc phải sau ngày bắt đầu",
      });
    }
  });

export type CustomerFormValues = z.infer<typeof customerSchema>;

interface CustomerFormDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  editingCustomer: CustomerResponse | null;
  rooms: RoomResponse[];
  onSuccess: (values: CustomerFormValues) => void;
  isMutating?: boolean;
}

function getDefaultValues(): CustomerFormValues {
  const dates = getDefaultContractDates();
  return {
    full_name: "",
    phone: "",
    email: "",
    cccd: "",
    date_of_birth: "",
    gender: "",
    place_of_origin: "",
    permanent_address: "",
    auto_contract: false,
    contract: {
      room_id: "",
      start_date: dates.start_date,
      end_date: dates.end_date,
      deposit: "",
    },
  };
}

function applyQrData(
  form: ReturnType<typeof useForm<CustomerFormValues>>,
  data: CccdQrData,
) {
  if (data.cccd) form.setValue("cccd", data.cccd, { shouldDirty: true });
  if (data.full_name) form.setValue("full_name", data.full_name, { shouldDirty: true });
  if (data.date_of_birth) {
    form.setValue("date_of_birth", data.date_of_birth, { shouldDirty: true });
  }
  if (data.gender) form.setValue("gender", data.gender, { shouldDirty: true });
  if (data.place_of_origin) {
    form.setValue("place_of_origin", data.place_of_origin, { shouldDirty: true });
  }
  if (data.permanent_address) {
    form.setValue("permanent_address", data.permanent_address, { shouldDirty: true });
  }
}

export function CustomerFormDialog({
  open,
  onOpenChange,
  editingCustomer,
  rooms,
  onSuccess,
  isMutating = false,
}: CustomerFormDialogProps) {
  const form = useForm<CustomerFormValues>({
    resolver: zodResolver(customerSchema),
    defaultValues: getDefaultValues(),
  });

  const watchAutoContract = useWatch({
    control: form.control,
    name: "auto_contract",
  });
  const availableRooms = rooms.filter((room) => room.status === 0);

  useEffect(() => {
    if (!open) return;

    if (editingCustomer) {
      form.reset({
        full_name: editingCustomer.full_name,
        phone: editingCustomer.phone ?? "",
        email: editingCustomer.email ?? "",
        cccd: editingCustomer.cccd ?? "",
        date_of_birth: (() => {
        const dob = editingCustomer.date_of_birth ?? "";
        return dob.match(/^(\d{2})\/(\d{2})\/(\d{4})$/)
          ? dob.replace(/^(\d{2})\/(\d{2})\/(\d{4})$/, "$3-$2-$1")
          : dob;
      })(),
        gender: editingCustomer.gender ?? "",
        place_of_origin: editingCustomer.place_of_origin ?? "",
        permanent_address:
          editingCustomer.permanent_address ?? editingCustomer.address ?? "",
        auto_contract: false,
        contract: {
          room_id: "",
          start_date: getDefaultContractDates().start_date,
          end_date: getDefaultContractDates().end_date,
          deposit: "",
        },
      });
      return;
    }

    form.reset(getDefaultValues());
  }, [open, editingCustomer, form]);

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="rounded-2xl max-h-[92vh] overflow-y-auto sm:max-w-[760px]">
        <DialogHeader>
          <DialogTitle>
            {editingCustomer ? "Chỉnh sửa khách thuê" : "Thêm khách thuê mới"}
          </DialogTitle>
        </DialogHeader>

        <Form {...form}>
          <form onSubmit={form.handleSubmit(onSuccess)} className="space-y-5">
            <CccdQrScanner
              onApply={(data) => applyQrData(form, data)}
              title="Quét CCCD khách thuê"
              description="Quét bằng camera hoặc tải ảnh CCCD để tự điền nhanh thông tin khách thuê."
            />

            {!editingCustomer ? (
              <div className="rounded-xl border bg-primary/5 px-4 py-3 text-sm text-muted-foreground">
                Tài khoản và mật khẩu mặc định của khách thuê sẽ là số điện thoại. Sau khi đăng nhập lần đầu, hệ thống sẽ bắt buộc đổi mật khẩu.
              </div>
            ) : null}

            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              <FormField
                control={form.control}
                name="full_name"
                render={({ field }) => (
                  <FormItem className="md:col-span-2">
                    <FormLabel className="text-[13px] font-semibold">Họ tên</FormLabel>
                    <FormControl>
                      <Input placeholder="Nguyễn Văn A" {...field} className="rounded-xl h-12 text-[15px] border-2" />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="phone"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel className="text-[13px] font-semibold">Số điện thoại</FormLabel>
                    <FormControl>
                      <Input placeholder="0912345678" {...field} className="rounded-xl h-12 text-[15px] border-2" />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="email"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel className="text-[13px] font-semibold">Email</FormLabel>
                    <FormControl>
                      <Input type="email" placeholder="tenant@email.com" {...field} className="rounded-xl h-12 text-[15px] border-2" />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="cccd"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel className="text-[13px] font-semibold">Số CCCD</FormLabel>
                    <FormControl>
                      <Input placeholder="012345678901" {...field} className="rounded-xl h-12 text-[15px] border-2" />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="date_of_birth"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel className="text-[13px] font-semibold">Ngày sinh</FormLabel>
                    <FormControl>
                      <Input type="date" {...field} className="rounded-xl h-12 text-[15px] border-2" />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="gender"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel className="text-[13px] font-semibold">Giới tính</FormLabel>
                    <Select key={field.value} defaultValue={field.value ?? ""} onValueChange={field.onChange}>
                      <FormControl>
                        <SelectTrigger className="rounded-xl h-12 text-[15px]">
                          <SelectValue placeholder="Chọn giới tính" />
                        </SelectTrigger>
                      </FormControl>
                      <SelectContent>
                        <SelectItem value="Nam">Nam</SelectItem>
                        <SelectItem value="Nữ">Nữ</SelectItem>
                        <SelectItem value="Khác">Khác</SelectItem>
                      </SelectContent>
                    </Select>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="place_of_origin"
                render={({ field }) => (
                  <FormItem className="md:col-span-2">
                    <FormLabel className="text-[13px] font-semibold">Quê quán</FormLabel>
                    <FormControl>
                      <Input placeholder="Quê quán trên CCCD" {...field} className="rounded-xl h-12 text-[15px] border-2" />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="permanent_address"
                render={({ field }) => (
                  <FormItem className="md:col-span-2">
                    <FormLabel className="text-[13px] font-semibold">Nơi thường trú</FormLabel>
                    <FormControl>
                      <Textarea
                        placeholder="Địa chỉ thường trú trên CCCD"
                        className="rounded-xl text-[15px] border-2 min-h-[96px]"
                        {...field}
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </div>

            {!editingCustomer ? (
              <>
                <div className="border-t pt-4">
                  <Controller
                    control={form.control}
                    name="auto_contract"
                    render={({ field }) => (
                      <div className="flex items-center gap-2">
                        <Checkbox
                          id="auto_contract"
                          checked={field.value ?? false}
                          onCheckedChange={(checked) => field.onChange(checked === true)}
                        />
                        <Label htmlFor="auto_contract" className="text-[13px] font-semibold cursor-pointer font-medium">
                          Tạo hợp đồng ngay
                        </Label>
                      </div>
                    )}
                  />
                </div>

                {watchAutoContract ? (
                  <div className="space-y-4 rounded-xl border bg-muted/20 p-4">
                    <div className="text-sm text-muted-foreground">
                      Hợp đồng mặc định sẽ kéo dài một tháng kể từ ngày hiện tại và chỉ cho chọn các phòng còn trống.
                    </div>

                    <FormField
                      control={form.control}
                      name="contract.room_id"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel className="text-[13px] font-semibold">Phòng</FormLabel>
                          <Select value={field.value} onValueChange={field.onChange}>
                            <FormControl>
                              <SelectTrigger className="rounded-xl h-12 text-[15px]">
                                <SelectValue placeholder="Chọn phòng trống" />
                              </SelectTrigger>
                            </FormControl>
                            <SelectContent>
                              {availableRooms.length === 0 ? (
                                <SelectItem value="_none" disabled>
                                  Không có phòng trống
                                </SelectItem>
                              ) : (
                                availableRooms.map((room) => (
                                  <SelectItem key={room.room_id} value={String(room.room_id)}>
                                    {room.room_number}
                                  </SelectItem>
                                ))
                              )}
                            </SelectContent>
                          </Select>
                          <FormMessage />
                        </FormItem>
                      )}
                    />

                    <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                      <FormField
                        control={form.control}
                        name="contract.start_date"
                        render={({ field }) => (
                          <FormItem>
                            <FormLabel className="text-[13px] font-semibold">Ngày bắt đầu</FormLabel>
                            <FormControl>
                              <Input type="date" {...field} className="rounded-xl h-12 text-[15px] border-2" />
                            </FormControl>
                            <FormMessage />
                          </FormItem>
                        )}
                      />

                      <FormField
                        control={form.control}
                        name="contract.end_date"
                        render={({ field }) => (
                          <FormItem>
                            <FormLabel className="text-[13px] font-semibold">Ngày kết thúc</FormLabel>
                            <FormControl>
                              <Input type="date" {...field} className="rounded-xl h-12 text-[15px] border-2" />
                            </FormControl>
                            <FormMessage />
                          </FormItem>
                        )}
                      />
                    </div>

                    <FormField
                      control={form.control}
                      name="contract.deposit"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel className="text-[13px] font-semibold">Tiền cọc</FormLabel>
                          <FormControl>
                            <Input placeholder="Ví dụ: 1000000" {...field} className="rounded-xl h-12 text-[15px] border-2" />
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />
                  </div>
                ) : null}
              </>
            ) : null}

            <DialogFooter>
              <Button
                type="button"
                variant="outline"
                onClick={() => onOpenChange(false)}
                disabled={isMutating}
               className="rounded-xl h-11 text-[15px] font-semibold btn-press">
                Hủy
              </Button>
              <Button type="submit" disabled={isMutating} className="rounded-xl h-11 text-[15px] font-semibold btn-press">
                {isMutating
                  ? editingCustomer
                    ? "Đang lưu..."
                    : "Đang tạo..."
                  : editingCustomer
                    ? "Lưu thay đổi"
                    : "Tạo khách thuê"}
              </Button>
            </DialogFooter>
          </form>
        </Form>
      </DialogContent>
    </Dialog>
  );
}
