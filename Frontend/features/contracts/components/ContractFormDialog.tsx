"use client";

import { useEffect } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { z } from "zod";

import { contractsApi } from "@/features/contracts/api";
import type { ContractResponse } from "@/features/contracts/types";
import type { CustomerResponse } from "@/features/customers/types";
import type { RoomResponse } from "@/features/rooms/types";

import { Button } from "@/components/ui/button";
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
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";

const FIVE_YEARS_AGO = () => {
  const d = new Date();
  d.setFullYear(d.getFullYear() - 5);
  return d;
};

const contractSchema = z
  .object({
    customer_id: z.string().min(1, "Vui lòng chọn khách thuê"),
    room_id: z.string().min(1, "Vui lòng chọn phòng"),
    start_date: z.string().min(1, "Ngày bắt đầu không được để trống"),
    end_date: z.string().min(1, "Ngày kết thúc không được để trống"),
    deposit: z.string().optional(),
    note: z.string().optional(),
    tax_mode: z.enum(["LANDLORD_BEARS", "TENANT_PASSTHROUGH"]).optional(),
  })
  .refine(
    (value) => {
      if (!value.start_date) return true;
      return new Date(value.start_date) >= FIVE_YEARS_AGO();
    },
    {
      message: "Ngày bắt đầu không hợp lệ (quá 5 năm trong quá khứ)",
      path: ["start_date"],
    }
  )
  .refine(
    (value) => {
      if (!value.start_date || !value.end_date) return true;
      return new Date(value.end_date) > new Date(value.start_date);
    },
    {
      message: "Ngày kết thúc phải sau ngày bắt đầu",
      path: ["end_date"],
    }
  );

const editContractSchema = z
  .object({
    start_date: z.string().min(1, "Ngày bắt đầu không được để trống"),
    end_date: z.string().min(1, "Ngày kết thúc không được để trống"),
    deposit: z.string().optional(),
    note: z.string().optional(),
    tax_mode: z.enum(["LANDLORD_BEARS", "TENANT_PASSTHROUGH"]).optional(),
  })
  .refine(
    (value) => {
      if (!value.start_date) return true;
      return new Date(value.start_date) >= FIVE_YEARS_AGO();
    },
    {
      message: "Ngày bắt đầu không hợp lệ (quá 5 năm trong quá khứ)",
      path: ["start_date"],
    }
  )
  .refine(
    (value) => {
      if (!value.start_date || !value.end_date) return true;
      return new Date(value.end_date) > new Date(value.start_date);
    },
    {
      message: "Ngày kết thúc phải sau ngày bắt đầu",
      path: ["end_date"],
    }
  );

type ContractFormValues = z.infer<typeof contractSchema>;
type EditContractFormValues = z.infer<typeof editContractSchema>;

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

interface ContractFormDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  editingContract: ContractResponse | null;
  rooms: RoomResponse[];
  customers: CustomerResponse[];
  onSuccess: (message: string) => void;
  onError: (message: string) => void;
}

export function ContractFormDialog({
  open,
  onOpenChange,
  editingContract,
  rooms,
  customers,
  onSuccess,
  onError,
}: ContractFormDialogProps) {
  const queryClient = useQueryClient();
  const isEditing = editingContract !== null;
  const defaultDates = getDefaultContractDates();
  const availableRooms = rooms.filter((room) => room.status === 0);

  const createForm = useForm<ContractFormValues>({
    resolver: zodResolver(contractSchema),
    defaultValues: {
      customer_id: "",
      room_id: "",
      start_date: defaultDates.start_date,
      end_date: defaultDates.end_date,
      deposit: "",
      note: "",
      tax_mode: "LANDLORD_BEARS",
    },
  });

  const editForm = useForm<EditContractFormValues>({
    resolver: zodResolver(editContractSchema),
    defaultValues: {
      start_date: "",
      end_date: "",
      deposit: "",
      note: "",
      tax_mode: "LANDLORD_BEARS",
    },
  });

  useEffect(() => {
    if (!open) return;

    if (isEditing && editingContract) {
      editForm.reset({
        start_date: editingContract.start_date,
        end_date: editingContract.end_date,
        deposit:
          editingContract.deposit != null ? String(editingContract.deposit) : "",
        note: editingContract.note ?? "",
        tax_mode: editingContract.tax_mode ?? "LANDLORD_BEARS",
      });
      return;
    }

    createForm.reset({
      customer_id: "",
      room_id: "",
      start_date: defaultDates.start_date,
      end_date: defaultDates.end_date,
      deposit: "",
      note: "",
      tax_mode: "LANDLORD_BEARS",
    });
  }, [
    open,
    isEditing,
    editingContract,
    editForm,
    createForm,
    defaultDates.start_date,
    defaultDates.end_date,
  ]);

  const invalidate = () => {
    queryClient.invalidateQueries({ queryKey: ["contracts"] });
    queryClient.invalidateQueries({ queryKey: ["rooms"] });
  };

  const createMutation = useMutation({
    mutationFn: (data: unknown) => contractsApi.create(data),
    onSuccess: () => {
      invalidate();
      onSuccess("Tạo hợp đồng thành công");
      onOpenChange(false);
    },
    onError: (error: Error) => {
      onError(error.message ?? "Tạo hợp đồng thất bại");
    },
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: number; data: unknown }) =>
      contractsApi.update(id, data),
    onSuccess: () => {
      invalidate();
      onSuccess("Cập nhật hợp đồng thành công");
      onOpenChange(false);
    },
    onError: (error: Error) => {
      onError(error.message ?? "Cập nhật hợp đồng thất bại");
    },
  });

  const isPending = createMutation.isPending || updateMutation.isPending;

  const handleCreate = (values: ContractFormValues) => {
    createMutation.mutate({
      customer_id: Number(values.customer_id),
      room_id: Number(values.room_id),
      start_date: values.start_date,
      end_date: values.end_date,
      ...(values.deposit?.trim() ? { deposit: Number(values.deposit) } : {}),
      ...(values.note?.trim() ? { note: values.note.trim() } : {}),
      tax_mode: values.tax_mode ?? "LANDLORD_BEARS",
    });
  };

  const handleEdit = (values: EditContractFormValues) => {
    if (!editingContract) return;
    updateMutation.mutate({
      id: editingContract.contract_id,
      data: {
        start_date: values.start_date,
        end_date: values.end_date,
        ...(values.deposit?.trim() ? { deposit: Number(values.deposit) } : {}),
        ...(values.note?.trim() ? { note: values.note.trim() } : {}),
        tax_mode: values.tax_mode ?? "LANDLORD_BEARS",
      },
    });
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent
        className={
          isEditing
            ? "sm:max-w-[480px] rounded-2xl"
            : "max-h-[90vh] overflow-y-auto sm:max-w-[560px] rounded-2xl"
        }>
        <DialogHeader>
          <DialogTitle>
            {isEditing
              ? `Chỉnh sửa hợp đồng #${editingContract?.contract_id}`
              : "Thêm hợp đồng mới"}
          </DialogTitle>
        </DialogHeader>

        {isEditing ? (
          <Form {...editForm}>
            <form
              onSubmit={editForm.handleSubmit(handleEdit)}
              className="space-y-4"
            >
              <FormField
                control={editForm.control}
                name="start_date"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel className="text-[13px] font-semibold">
                      Ngày bắt đầu <span className="text-destructive">*</span>
                    </FormLabel>
                    <FormControl>
                      <Input type="date" {...field} className="rounded-xl h-12 text-[15px] border-2" />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
              <FormField
                control={editForm.control}
                name="end_date"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel className="text-[13px] font-semibold">
                      Ngày kết thúc <span className="text-destructive">*</span>
                    </FormLabel>
                    <FormControl>
                      <Input type="date" {...field} className="rounded-xl h-12 text-[15px] border-2" />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
              <FormField
                control={editForm.control}
                name="deposit"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel className="text-[13px] font-semibold">Tiền đặt cọc (VNĐ)</FormLabel>
                    <FormControl>
                      <Input type="number" min={0} {...field} className="rounded-xl h-12 text-[15px] border-2" />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
              <FormField
                control={editForm.control}
                name="note"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel className="text-[13px] font-semibold">Ghi chú</FormLabel>
                    <FormControl>
                      <Textarea rows={3} {...field} className="rounded-xl text-[15px] border-2" />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
              <FormField
                control={editForm.control}
                name="tax_mode"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel className="text-[13px] font-semibold">Chế độ thuế VAT</FormLabel>
                    <Select value={field.value ?? "LANDLORD_BEARS"} onValueChange={field.onChange}>
                      <FormControl>
                        <SelectTrigger className="rounded-xl h-12 text-[15px]">
                          <SelectValue />
                        </SelectTrigger>
                      </FormControl>
                      <SelectContent>
                        <SelectItem value="LANDLORD_BEARS">Chủ trọ chịu thuế (mặc định)</SelectItem>
                        <SelectItem value="TENANT_PASSTHROUGH">Cộng VAT 5% vào hóa đơn tenant</SelectItem>
                      </SelectContent>
                    </Select>
                    <p className="text-xs text-muted-foreground">
                      Theo Luật GTGT 48/2024 (01/01/2026). TNCN không pass-through.
                    </p>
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
                  {isPending ? "Đang lưu..." : "Cập nhật"}
                </Button>
              </DialogFooter>
            </form>
          </Form>
        ) : (
          <Form {...createForm}>
            <form
              onSubmit={createForm.handleSubmit(handleCreate)}
              className="space-y-4"
            >
              <div className="rounded-md border bg-muted/40 p-3 text-sm">
                Hợp đồng mới mặc định thời hạn 1 tháng từ ngày hiện tại. Danh
                sách phòng chỉ hiển thị phòng trống.
              </div>

              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                <FormField
                  control={createForm.control}
                  name="customer_id"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel className="text-[13px] font-semibold">
                        Khách thuê <span className="text-destructive">*</span>
                      </FormLabel>
                      <Select value={field.value} onValueChange={field.onChange}>
                        <FormControl>
                          <SelectTrigger className="rounded-xl h-12 text-[15px]">
                            <SelectValue placeholder="Chọn khách thuê" />
                          </SelectTrigger>
                        </FormControl>
                        <SelectContent>
                          {customers.length === 0 ? (
                            <SelectItem value="_none" disabled>
                              Không có khách thuê
                            </SelectItem>
                          ) : (
                            customers.map((customer) => (
                              <SelectItem
                                key={customer.customer_id}
                                value={String(customer.customer_id)}
                              >
                                {customer.full_name}
                                {customer.phone ? (
                                  <span className="ml-2 text-xs text-muted-foreground">
                                    {customer.phone}
                                  </span>
                                ) : null}
                              </SelectItem>
                            ))
                          )}
                        </SelectContent>
                      </Select>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={createForm.control}
                  name="room_id"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel className="text-[13px] font-semibold">
                        Phòng <span className="text-destructive">*</span>
                      </FormLabel>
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
                      <p className="text-xs text-muted-foreground">
                        Chỉ hiển thị phòng trống.
                      </p>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>

              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                <FormField
                  control={createForm.control}
                  name="start_date"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel className="text-[13px] font-semibold">
                        Ngày bắt đầu <span className="text-destructive">*</span>
                      </FormLabel>
                      <FormControl>
                        <Input type="date" {...field} className="rounded-xl h-12 text-[15px] border-2" />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={createForm.control}
                  name="end_date"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel className="text-[13px] font-semibold">
                        Ngày kết thúc <span className="text-destructive">*</span>
                      </FormLabel>
                      <FormControl>
                        <Input type="date" {...field} className="rounded-xl h-12 text-[15px] border-2" />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>

              <FormField
                control={createForm.control}
                name="deposit"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel className="text-[13px] font-semibold">Tiền đặt cọc (VNĐ)</FormLabel>
                    <FormControl>
                      <Input
                        type="number"
                        min={0}
                        placeholder="VD: 3000000"
                        {...field} className="rounded-xl h-12 text-[15px] border-2" />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={createForm.control}
                name="note"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel className="text-[13px] font-semibold">Ghi chú</FormLabel>
                    <FormControl>
                      <Textarea
                        placeholder="Ghi chú thêm (không bắt buộc)"
                        rows={3}
                        {...field} className="rounded-xl text-[15px] border-2" />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={createForm.control}
                name="tax_mode"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel className="text-[13px] font-semibold">Chế độ thuế VAT</FormLabel>
                    <Select value={field.value ?? "LANDLORD_BEARS"} onValueChange={field.onChange}>
                      <FormControl>
                        <SelectTrigger className="rounded-xl h-12 text-[15px]">
                          <SelectValue />
                        </SelectTrigger>
                      </FormControl>
                      <SelectContent>
                        <SelectItem value="LANDLORD_BEARS">Chủ trọ chịu thuế (mặc định)</SelectItem>
                        <SelectItem value="TENANT_PASSTHROUGH">Cộng VAT 5% vào hóa đơn tenant</SelectItem>
                      </SelectContent>
                    </Select>
                    <p className="text-xs text-muted-foreground">
                      Theo Luật GTGT 48/2024 (01/01/2026). TNCN luôn do chủ trọ chịu.
                    </p>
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
                  {isPending ? "Đang lưu..." : "Tạo hợp đồng"}
                </Button>
              </DialogFooter>
            </form>
          </Form>
        )}
      </DialogContent>
    </Dialog>
  );
}
