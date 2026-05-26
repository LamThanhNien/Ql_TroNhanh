"use client";

import { useCallback, useMemo, useRef, useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { FileDown, Upload } from "lucide-react";
import { toast } from "sonner";

import type { RoomResponse } from "@/features/rooms/types";
import type { SoDienNuocBulk } from "@/features/utilities/types";
import { useUtilitiesByPeriod } from "@/features/utilities/hooks";

import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
  SheetFooter,
} from "@/components/ui/sheet";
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

const MONTHS = Array.from({ length: 12 }, (_, i) => ({
  value: String(i + 1),
  label: `Tháng ${i + 1}`,
}));

const currentYear = new Date().getFullYear();

const bulkHeaderSchema = z.object({
  month: z.string().min(1, "Vui lòng chọn tháng").refine((v) => {
    const n = Number(v);
    return n >= 1 && n <= 12;
  }, "Tháng không hợp lệ"),
  year: z.string().min(1, "Năm không được để trống").refine((v) => {
    const n = Number(v);
    return Number.isFinite(n) && n > 2000;
  }, "Năm không hợp lệ"),
});

type BulkHeaderValues = z.infer<typeof bulkHeaderSchema>;

interface BulkEntryDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  roomsList: RoomResponse[];
  onSubmit: (data: SoDienNuocBulk) => void;
  onDownloadTemplate: (month: number, year: number) => void;
  onImportExcel: (file: File) => void;
  isPending: boolean;
  isImporting?: boolean;
}

type BulkRow = {
  electric_start: string;
  electric_end: string;
  water_start: string;
  water_end: string;
};

const emptyRow: BulkRow = {
  electric_start: "",
  electric_end: "",
  water_start: "",
  water_end: "",
};

export function BulkEntryDialog({
  open,
  onOpenChange,
  roomsList,
  onSubmit,
  onDownloadTemplate,
  onImportExcel,
  isPending,
  isImporting = false,
}: BulkEntryDialogProps) {
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const [bulkRows, setBulkRows] = useState<Record<number, BulkRow>>({});

  const bulkForm = useForm<BulkHeaderValues>({
    resolver: zodResolver(bulkHeaderSchema),
    defaultValues: {
      month: String(new Date().getMonth() + 1),
      year: String(currentYear),
    },
  });

  const watchedMonth = Number(bulkForm.watch("month"));
  const watchedYear = Number(bulkForm.watch("year"));
  const validPeriod =
    Number.isFinite(watchedMonth) &&
    watchedMonth >= 1 &&
    watchedMonth <= 12 &&
    Number.isFinite(watchedYear) &&
    watchedYear > 2000;
  const { data: periodEntries } = useUtilitiesByPeriod(
    validPeriod ? watchedMonth : null,
    validPeriod ? watchedYear : null,
  );
  const takenRoomIds = useMemo(
    () => new Set((periodEntries ?? []).map((entry) => entry.room_id)),
    [periodEntries],
  );
  const availableRooms = useMemo(
    () => roomsList.filter((room) => !takenRoomIds.has(room.room_id)),
    [roomsList, takenRoomIds],
  );

  const handleOpenChange = useCallback(
    (nextOpen: boolean) => {
      if (nextOpen) {
        bulkForm.reset({
          month: String(new Date().getMonth() + 1),
          year: String(currentYear),
        });
        const initial: Record<number, BulkRow> = {};
        roomsList.forEach((room) => {
          initial[room.room_id] = { ...emptyRow };
        });
        setBulkRows(initial);
      }
      onOpenChange(nextOpen);
    },
    [bulkForm, onOpenChange, roomsList]
  );

  const updateBulkRow = (roomId: number, field: keyof BulkRow, value: string) => {
    setBulkRows((prev) => ({
      ...prev,
      [roomId]: {
        ...(prev[roomId] ?? emptyRow),
        [field]: value,
      },
    }));
  };

  const handleBulkSubmit = (headerValues: BulkHeaderValues) => {
    const records = availableRooms
      .filter((room) => {
        const row = bulkRows[room.room_id];
        return row?.electric_end.trim() && row?.water_end.trim();
      })
      .map((room) => {
        const row = bulkRows[room.room_id];
        return {
          room_id: room.room_id,
          electric_start: row.electric_start.trim() ? Number(row.electric_start) : 0,
          electric_end: Number(row.electric_end),
          water_start: row.water_start.trim() ? Number(row.water_start) : 0,
          water_end: Number(row.water_end),
        };
      });

    if (records.length === 0) {
      toast.error("Vui lòng nhập chỉ số cho ít nhất một phòng");
      return;
    }

    onSubmit({
      month: Number(headerValues.month),
      year: Number(headerValues.year),
      records,
    });
  };

  return (
    <Sheet open={open} onOpenChange={handleOpenChange}>
      <SheetContent side="right" className="w-full sm:max-w-4xl overflow-y-auto">
        <SheetHeader>
          <SheetTitle>Nhập chỉ số hàng loạt</SheetTitle>
        </SheetHeader>

        <div className="mt-6 space-y-6">
          <Form {...bulkForm}>
            <form className="flex gap-4 items-end">
              <FormField
                control={bulkForm.control}
                name="month"
                render={({ field }) => (
                  <FormItem className="flex-1">
                    <FormLabel className="text-[13px] font-semibold">Tháng</FormLabel>
                    <Select value={field.value} onValueChange={field.onChange}>
                      <FormControl>
                        <SelectTrigger className="rounded-xl h-12 text-[15px]">
                          <SelectValue placeholder="Tháng" />
                        </SelectTrigger>
                      </FormControl>
                      <SelectContent>
                        {MONTHS.map((month) => (
                          <SelectItem key={month.value} value={month.value}>
                            {month.label}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={bulkForm.control}
                name="year"
                render={({ field }) => (
                  <FormItem className="flex-1">
                    <FormLabel className="text-[13px] font-semibold">Năm</FormLabel>
                    <FormControl>
                      <Input
                        type="number"
                        min={2000}
                        max={2100}
                        placeholder={String(currentYear)}
                        {...field}
                        className="rounded-xl h-12 text-[15px] border-2"
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </form>
          </Form>

          <div className="flex flex-wrap gap-2">
            <Button
              type="button"
              variant="outline"
              className="rounded-xl h-10 text-[14px] font-semibold btn-press"
              onClick={() =>
                onDownloadTemplate(
                  Number(bulkForm.getValues("month")),
                  Number(bulkForm.getValues("year"))
                )
              }
            >
              <FileDown className="mr-2 h-4 w-4" />
              Tải mẫu Excel
            </Button>
            <input
              ref={fileInputRef}
              type="file"
              accept=".xlsx"
              className="hidden"
              onChange={(event) => {
                const file = event.target.files?.[0];
                if (file) onImportExcel(file);
                event.currentTarget.value = "";
              }}
            />
            <Button
              type="button"
              variant="outline"
              className="rounded-xl h-10 text-[14px] font-semibold btn-press"
              disabled={isImporting}
              onClick={() => fileInputRef.current?.click()}
            >
              <Upload className="mr-2 h-4 w-4" />
              {isImporting ? "Đang import..." : "Import Excel"}
            </Button>
          </div>

          {roomsList.length === 0 ? (
            <p className="text-sm text-muted-foreground text-center py-8">
              Không có phòng nào để nhập chỉ số
            </p>
          ) : availableRooms.length === 0 ? (
            <p className="text-sm text-muted-foreground text-center py-8">
              Tất cả phòng đã có chỉ số cho kỳ {String(watchedMonth).padStart(2, "0")}/{watchedYear}.
              Đổi tháng/năm hoặc dùng "Cập nhật" trên từng dòng.
            </p>
          ) : (
            <>
              {takenRoomIds.size > 0 && (
                <p className="text-xs text-muted-foreground">
                  Đã bỏ qua {takenRoomIds.size} phòng có sẵn chỉ số cho kỳ này.
                </p>
              )}
              <div className="rounded-lg border overflow-x-auto">
                <table className="w-full min-w-[720px] text-sm">
                  <thead className="bg-muted/50">
                    <tr>
                      <th className="text-left px-4 py-3 font-medium">Phòng</th>
                      <th className="text-left px-4 py-3 font-medium">Điện đầu</th>
                      <th className="text-left px-4 py-3 font-medium">Điện cuối</th>
                      <th className="text-left px-4 py-3 font-medium">Nước đầu</th>
                      <th className="text-left px-4 py-3 font-medium">Nước cuối</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y">
                    {availableRooms.map((room) => {
                      const row = bulkRows[room.room_id] ?? emptyRow;
                      return (
                        <tr key={room.room_id} className="hover:bg-muted/30">
                          <td className="px-4 py-2 font-medium">{room.room_number}</td>
                          {(["electric_start", "electric_end", "water_start", "water_end"] as const).map((field) => (
                            <td key={field} className="px-4 py-2">
                              <Input
                                type="number"
                                min={0}
                                placeholder="0"
                                value={row[field]}
                                onChange={(event) =>
                                  updateBulkRow(room.room_id, field, event.target.value)
                                }
                                className="rounded-xl text-[15px] border-2 h-9 w-24"
                              />
                            </td>
                          ))}
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </div>

        <SheetFooter className="mt-6 gap-2">
          <Button
            variant="outline"
            onClick={() => onOpenChange(false)}
            disabled={isPending || isImporting}
            className="rounded-xl h-11 text-[15px] font-semibold btn-press"
          >
            Hủy
          </Button>
          <Button
            onClick={bulkForm.handleSubmit(handleBulkSubmit)}
            disabled={isPending || isImporting || availableRooms.length === 0}
            className="rounded-xl h-11 text-[15px] font-semibold btn-press"
          >
            {isPending ? "Đang lưu..." : "Lưu tất cả"}
          </Button>
        </SheetFooter>
      </SheetContent>
    </Sheet>
  );
}
