"use client";

import { useEffect, useMemo } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";

import type { SoDienNuocResponse, SoDienNuocCreate } from "@/features/utilities/types";
import type { RoomResponse } from "@/features/rooms/types";
import { useUtilitiesByPeriod } from "@/features/utilities/hooks";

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

// ─── Constants ───────────────────────────────────────────────────────────────

const MONTHS = Array.from({ length: 12 }, (_, i) => ({
  value: String(i + 1),
  label: `Tháng ${i + 1}`,
}));

const currentYear = new Date().getFullYear();

// ─── Zod schema ──────────────────────────────────────────────────────────────

const utilitySchema = z.object({
  room_id: z.string().min(1, "Vui lòng chọn phòng"),
  month: z
    .string()
    .min(1, "Vui lòng chọn tháng")
    .refine((v) => {
      const n = Number(v);
      return n >= 1 && n <= 12;
    }, "Tháng không hợp lệ"),
  year: z
    .string()
    .min(1, "Năm không được để trống")
    .refine((v) => !isNaN(Number(v)) && Number(v) > 2000, "Năm không hợp lệ"),
  electric_start: z.string().optional(),
  electric_end: z.string().optional(),
  water_start: z.string().optional(),
  water_end: z.string().optional(),
});

type UtilityFormValues = z.infer<typeof utilitySchema>;

// ─── Props ───────────────────────────────────────────────────────────────────

type UtilityUpdatePayload = Pick<
  SoDienNuocCreate,
  "electric_start" | "water_start" | "electric_end" | "water_end"
>;

interface UtilityFormDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  editingEntry: SoDienNuocResponse | null;
  roomsList: RoomResponse[];
  meterMode: "MANUAL" | "IOT";
  onSubmit: (
    payload: SoDienNuocCreate | { id: number; data: UtilityUpdatePayload }
  ) => void;
  isPending: boolean;
}

// ─── Component ───────────────────────────────────────────────────────────────

export function UtilityFormDialog({
  open,
  onOpenChange,
  editingEntry,
  roomsList,
  meterMode,
  onSubmit,
  isPending,
}: UtilityFormDialogProps) {
  const isEditing = !!editingEntry;
  const endEditable = meterMode === "MANUAL";
  const form = useForm<UtilityFormValues>({
    resolver: zodResolver(utilitySchema),
    defaultValues: {
      room_id: "",
      month: String(new Date().getMonth() + 1),
      year: String(currentYear),
      electric_start: "",
      electric_end: "",
      water_start: "",
      water_end: "",
    },
  });

  // Reset form whenever the dialog opens or editingEntry changes
  useEffect(() => {
    if (open) {
      if (editingEntry) {
        form.reset({
          room_id: String(editingEntry.room_id),
          month: String(editingEntry.month),
          year: String(editingEntry.year),
          electric_start:
            editingEntry.electric_start != null
              ? String(editingEntry.electric_start)
              : "",
          electric_end:
            editingEntry.electric_end != null
              ? String(editingEntry.electric_end)
              : "",
          water_start:
            editingEntry.water_start != null
              ? String(editingEntry.water_start)
              : "",
          water_end:
            editingEntry.water_end != null
              ? String(editingEntry.water_end)
              : "",
        });
      } else {
        form.reset({
          room_id: "",
          month: String(new Date().getMonth() + 1),
          year: String(currentYear),
          electric_start: "",
          electric_end: "",
          water_start: "",
          water_end: "",
        });
      }
    }
  }, [open, editingEntry, form]);

  // Watch month/year to filter room dropdown by existing entries for that period.
  const watchedMonth = form.watch("month");
  const watchedYear = form.watch("year");
  const periodMonth = Number(watchedMonth);
  const periodYear = Number(watchedYear);
  const { data: periodEntries } = useUtilitiesByPeriod(
    !isEditing && Number.isFinite(periodMonth) && periodMonth >= 1 && periodMonth <= 12
      ? periodMonth
      : null,
    !isEditing && Number.isFinite(periodYear) && periodYear > 2000 ? periodYear : null,
  );
  const takenRoomIds = useMemo(
    () => new Set((periodEntries ?? []).map((entry) => entry.room_id)),
    [periodEntries],
  );
  const availableRooms = useMemo(
    () => (isEditing ? roomsList : roomsList.filter((r) => !takenRoomIds.has(r.room_id))),
    [isEditing, roomsList, takenRoomIds],
  );

  const handleFormSubmit = (values: UtilityFormValues) => {
    if (editingEntry) {
      const updatePayload: UtilityUpdatePayload = {
        ...(values.electric_start?.trim()
          ? { electric_start: Number(values.electric_start) }
          : {}),
        ...(values.water_start?.trim()
          ? { water_start: Number(values.water_start) }
          : {}),
        ...(endEditable && values.electric_end?.trim()
          ? { electric_end: Number(values.electric_end) }
          : {}),
        ...(endEditable && values.water_end?.trim()
          ? { water_end: Number(values.water_end) }
          : {}),
      };
      onSubmit({ id: editingEntry.id, data: updatePayload });
      return;
    }

    const payload: SoDienNuocCreate = {
      room_id: Number(values.room_id),
      month: Number(values.month),
      year: Number(values.year),
      ...(values.electric_start?.trim()
        ? { electric_start: Number(values.electric_start) }
        : {}),
      ...(values.electric_end?.trim()
        ? { electric_end: Number(values.electric_end) }
        : {}),
      ...(values.water_start?.trim()
        ? { water_start: Number(values.water_start) }
        : {}),
      ...(values.water_end?.trim()
        ? { water_end: Number(values.water_end) }
        : {}),
    };
    onSubmit(payload);
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="rounded-2xl sm:max-w-[500px]">
        <DialogHeader>
          <DialogTitle>
            {isEditing
              ? meterMode === "MANUAL"
                ? "Cập nhật chỉ số"
                : "Đồng bộ chỉ số đầu"
              : meterMode === "IOT"
                ? "Khởi tạo chỉ số đầu (phòng cũ)"
                : "Thêm chỉ số điện nước"}
          </DialogTitle>
          <p className="text-xs text-muted-foreground pt-1">
            {meterMode === "MANUAL"
              ? isEditing
                ? "Chế độ nhập tay: có thể sửa cả chỉ số đầu và chỉ số cuối."
                : ""
              : isEditing
                ? "Chế độ IoT: chỉ cho phép sửa chỉ số đầu. Chỉ số cuối cập nhật qua IoT/đợt chốt."
                : "Chế độ IoT: dùng để khởi tạo chỉ số đồng hồ ban đầu cho phòng cũ. Chỉ số cuối sẽ tự cập nhật qua thiết bị IoT."}
          </p>
        </DialogHeader>

        <Form {...form}>
          <form
            onSubmit={form.handleSubmit(handleFormSubmit)}
            className="space-y-4"
          >
            {/* Room */}
            <FormField
              control={form.control}
              name="room_id"
              render={({ field }) => (
                <FormItem>
                  <FormLabel className="text-[13px] font-semibold">
                    Phòng <span className="text-destructive">*</span>
                  </FormLabel>
                  <Select
                    value={field.value}
                    onValueChange={field.onChange}
                    disabled={isEditing}
                  >
                    <FormControl>
                      <SelectTrigger className="rounded-xl h-12 text-[15px]">
                        <SelectValue placeholder="Chọn phòng" />
                      </SelectTrigger>
                    </FormControl>
                    <SelectContent>
                      {availableRooms.length === 0 ? (
                        <div className="px-2 py-3 text-sm text-muted-foreground">
                          Tất cả phòng đã có chỉ số cho kỳ này
                        </div>
                      ) : (
                        availableRooms.map((r) => (
                          <SelectItem
                            key={r.room_id}
                            value={String(r.room_id)}
                          >
                            {r.room_number}
                          </SelectItem>
                        ))
                      )}
                    </SelectContent>
                  </Select>
                  <FormMessage />
                </FormItem>
              )}
            />

            {/* Month + Year in one row */}
            <div className="grid grid-cols-2 gap-4">
              <FormField
                control={form.control}
                name="month"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel className="text-[13px] font-semibold">
                      Tháng <span className="text-destructive">*</span>
                    </FormLabel>
                    <Select
                      value={field.value}
                      onValueChange={field.onChange}
                      disabled={isEditing}
                    >
                      <FormControl>
                        <SelectTrigger className="rounded-xl h-12 text-[15px]">
                          <SelectValue placeholder="Tháng" />
                        </SelectTrigger>
                      </FormControl>
                      <SelectContent>
                        {MONTHS.map((m) => (
                          <SelectItem key={m.value} value={m.value}>
                            {m.label}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="year"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel className="text-[13px] font-semibold">
                      Năm <span className="text-destructive">*</span>
                    </FormLabel>
                    <FormControl>
                      <Input
                        type="number"
                        min={2000}
                        max={2100}
                        placeholder={String(currentYear)}
                        disabled={isEditing}
                        {...field} className="rounded-xl h-12 text-[15px] border-2" />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </div>

            {/* Electric readings */}
            <div className="rounded-lg border p-4 space-y-3">
              <p className="text-sm font-medium">Chỉ số điện</p>
              <div className={endEditable ? "grid grid-cols-2 gap-4" : ""}>
                <FormField
                  control={form.control}
                  name="electric_start"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel className="text-[13px] font-semibold text-xs">
                        Chỉ số đầu (kWh)
                      </FormLabel>
                      <FormControl>
                        <Input
                          type="number"
                          min={0}
                          placeholder="0"
                          {...field} className="rounded-xl h-12 text-[15px] border-2" />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
                {endEditable && (
                  <FormField
                    control={form.control}
                    name="electric_end"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel className="text-[13px] font-semibold text-xs">
                          Chỉ số cuối (kWh)
                        </FormLabel>
                        <FormControl>
                          <Input
                            type="number"
                            min={0}
                            placeholder="0"
                            {...field} className="rounded-xl h-12 text-[15px] border-2" />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />
                )}
              </div>
              {!endEditable && editingEntry && (
                <p className="text-xs text-muted-foreground">
                  Chỉ số cuối hiện tại: <span className="font-mono">{editingEntry.electric_end}</span> kWh (chỉ đọc)
                </p>
              )}
            </div>

            {/* Water readings */}
            <div className="rounded-lg border p-4 space-y-3">
              <p className="text-sm font-medium">Chỉ số nước</p>
              <div className={endEditable ? "grid grid-cols-2 gap-4" : ""}>
                <FormField
                  control={form.control}
                  name="water_start"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel className="text-[13px] font-semibold text-xs">
                        Chỉ số đầu (m³)
                      </FormLabel>
                      <FormControl>
                        <Input
                          type="number"
                          min={0}
                          placeholder="0"
                          {...field} className="rounded-xl h-12 text-[15px] border-2" />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
                {endEditable && (
                  <FormField
                    control={form.control}
                    name="water_end"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel className="text-[13px] font-semibold text-xs">
                          Chỉ số cuối (m³)
                        </FormLabel>
                        <FormControl>
                          <Input
                            type="number"
                            min={0}
                            placeholder="0"
                            {...field} className="rounded-xl h-12 text-[15px] border-2" />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />
                )}
              </div>
              {!endEditable && editingEntry && (
                <p className="text-xs text-muted-foreground">
                  Chỉ số cuối hiện tại: <span className="font-mono">{editingEntry.water_end}</span> m³ (chỉ đọc)
                </p>
              )}
            </div>

            <DialogFooter className="pt-2">
              <Button
                type="button"
                variant="outline"
                onClick={() => onOpenChange(false)}
                disabled={isPending}
               className="rounded-xl h-11 text-[15px] font-semibold btn-press">
                Hủy
              </Button>
              <Button
                type="submit"
                disabled={isPending || (!isEditing && availableRooms.length === 0)}
                className="rounded-xl h-11 text-[15px] font-semibold btn-press"
              >
                {isPending
                  ? "Đang lưu..."
                  : isEditing
                  ? meterMode === "MANUAL"
                    ? "Cập nhật"
                    : "Đồng bộ"
                  : "Thêm chỉ số"}
              </Button>
            </DialogFooter>
          </form>
        </Form>
      </DialogContent>
    </Dialog>
  );
}
