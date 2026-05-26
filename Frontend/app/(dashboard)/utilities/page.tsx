"use client";

import { useState, useMemo, useCallback } from "react";
import { toast } from "sonner";
import { CheckCircle2, LayoutList, Plus } from "lucide-react";

import type { SoDienNuocResponse, SoDienNuocCreate, SoDienNuocBulk } from "@/features/utilities/types";
import {
  useUtilities,
  useCreateUtility,
  useUpdateUtility,
  useDeleteUtility,
  useBulkCreateUtilities,
  useConfirmIotUtility,
  useImportUtilityExcel,
} from "@/features/utilities/hooks";
import { utilitiesApi } from "@/features/utilities/api";
import { getUtilityColumns } from "@/features/utilities/components/UtilityColumns";
import { UtilityFormDialog } from "@/features/utilities/components/UtilityFormDialog";
import { BulkEntryDialog } from "@/features/utilities/components/BulkEntryDialog";

import { useRooms } from "@/features/rooms/hooks";
import type { RoomResponse } from "@/features/rooms/types";

import { DataTable } from "@/components/shared/DataTable";
import { PageHeader } from "@/components/shared/PageHeader";
import { ConfirmDialog } from "@/components/shared/ConfirmDialog";

import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { IotHealthBadge } from "@/features/iot/components/IotHealthBadge";
import { RealtimeRoomStatus } from "@/features/iot/components/RealtimeRoomStatus";
import { useAuth } from "@/lib/auth";
import { useConfig, useUpdateMeterMode } from "@/features/config/hooks";
import { Badge } from "@/components/ui/badge";

// ─── Month / Year helpers ─────────────────────────────────────────────────────

const MONTHS = Array.from({ length: 12 }, (_, i) => ({
  value: String(i + 1),
  label: `Tháng ${i + 1}`,
}));

const currentYear = new Date().getFullYear();

// ─── Main page component ─────────────────────────────────────────────────────

export default function UtilitiesPage() {
  // Filter / pagination state
  const [page, setPage] = useState(1);
  const [filterMonth, setFilterMonth] = useState<string>(
    String(new Date().getMonth() + 1)
  );
  const [filterYear, setFilterYear] = useState<string>(String(currentYear));
  const [filterRoomId, setFilterRoomId] = useState<string>("all");

  const { isAdmin } = useAuth();
  const { data: configData } = useConfig();
  const meterMode: "MANUAL" | "IOT" = configData?.meter_mode ?? "MANUAL";
  const updateMeterMode = useUpdateMeterMode();

  const handleMeterModeChange = (value: "MANUAL" | "IOT") => {
    updateMeterMode.mutate(value, {
      onSuccess: () => toast.success(value === "IOT" ? "Đã bật chế độ IoT" : "Đã chuyển về nhập tay"),
      onError: (err: Error) => toast.error(err.message ?? "Đổi chế độ thất bại"),
    });
  };

  // Dialog state
  const [dialogOpen, setDialogOpen] = useState(false);
  const [editingEntry, setEditingEntry] = useState<SoDienNuocResponse | null>(
    null
  );

  // Delete confirmation state
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deletingEntry, setDeletingEntry] =
    useState<SoDienNuocResponse | null>(null);

  // Bulk sheet state
  const [bulkOpen, setBulkOpen] = useState(false);

  // ── Queries ──────────────────────────────────────────────────────────────────
  const filters = {
    page,
    page_size: 10,
    ...(filterMonth !== "all" ? { month: Number(filterMonth) } : {}),
    ...(filterYear ? { year: Number(filterYear) } : {}),
    ...(filterRoomId !== "all" ? { room_id: Number(filterRoomId) } : {}),
  };

  const { data: queryData, isLoading } = useUtilities(filters);
  const entries: SoDienNuocResponse[] = useMemo(
    () => queryData?.items ?? [],
    [queryData?.items]
  );
  const pagination = queryData?.pagination ?? null;

  // Rooms list for filters and dialogs
  const { data: roomsQueryData } = useRooms({ page_size: 500 });
  const roomsList: RoomResponse[] = useMemo(
    () => roomsQueryData?.items ?? [],
    [roomsQueryData?.items]
  );

  const getRoomNumber = useCallback(
    (id: number) =>
      roomsList.find((r) => r.room_id === id)?.room_number ?? String(id),
    [roomsList]
  );

  // ── Mutations ────────────────────────────────────────────────────────────────
  const createMutation = useCreateUtility();
  const updateMutation = useUpdateUtility();
  const deleteMutation = useDeleteUtility();
  const bulkMutation = useBulkCreateUtilities();
  const importExcelMutation = useImportUtilityExcel();
  const confirmIotMutation = useConfirmIotUtility();

  // ── Handlers ─────────────────────────────────────────────────────────────────
  const handleOpenCreate = useCallback(() => {
    setEditingEntry(null);
    setDialogOpen(true);
  }, []);

  const handleOpenEdit = useCallback((entry: SoDienNuocResponse) => {
    setEditingEntry(entry);
    setDialogOpen(true);
  }, []);

  const handleOpenDelete = useCallback((entry: SoDienNuocResponse) => {
    setDeletingEntry(entry);
    setDeleteOpen(true);
  }, []);

  const handleFormSubmit = (
    payload:
      | SoDienNuocCreate
      | { id: number; data: Pick<SoDienNuocCreate, "electric_start" | "water_start"> }
  ) => {
    if ("id" in payload) {
      updateMutation.mutate(payload, {
        onSuccess: () => {
          toast.success("Đồng bộ chỉ số đầu thành công");
          setDialogOpen(false);
        },
        onError: (err: Error) => {
          toast.error(err.message ?? "Đồng bộ chỉ số thất bại");
        },
      });
    } else {
      createMutation.mutate(payload, {
        onSuccess: () => {
          toast.success("Thêm chỉ số thành công");
          setDialogOpen(false);
        },
        onError: (err: Error) => {
          toast.error(err.message ?? "Thêm chỉ số thất bại");
        },
      });
    }
  };

  const handleBulkSubmit = (data: SoDienNuocBulk) => {
    bulkMutation.mutate(data, {
      onSuccess: () => {
        toast.success("Nhập hàng loạt thành công");
        setBulkOpen(false);
      },
      onError: (err: Error) => {
        toast.error(err.message ?? "Nhập hàng loạt thất bại");
      },
    });
  };

  const handleDownloadTemplate = async (month: number, year: number) => {
    try {
      const response = await utilitiesApi.downloadTemplate(month, year);
      const url = window.URL.createObjectURL(response.data);
      const link = document.createElement("a");
      link.href = url;
      link.download = `mau_nhap_dien_nuoc_${String(month).padStart(2, "0")}_${year}.xlsx`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Tải mẫu Excel thất bại");
    }
  };

  const handleImportExcel = (file: File) => {
    importExcelMutation.mutate(file, {
      onSuccess: () => {
        toast.success("Import Excel thành công");
        setBulkOpen(false);
      },
      onError: (err: Error) => {
        toast.error(err.message ?? "Import Excel thất bại");
      },
    });
  };

  const handleFilterMonthChange = (value: string) => {
    setFilterMonth(value);
    setPage(1);
  };

  const handleFilterRoomChange = (value: string) => {
    setFilterRoomId(value);
    setPage(1);
  };

  // ── Columns (memoised) ──────────────────────────────────────────────────────
  const canDeleteUtility = isAdmin();
  const columns = useMemo(
    () =>
      getUtilityColumns({
        onEdit: handleOpenEdit,
        onDelete: handleOpenDelete,
        getRoomNumber,
        canDelete: canDeleteUtility,
      }),
    [getRoomNumber, handleOpenDelete, handleOpenEdit, canDeleteUtility]
  );

  const pendingIotReadings = useMemo(
    () =>
      entries.filter(
        (entry) =>
          entry.source === "IOT" &&
          entry.confirmation_status === "PENDING_CONFIRM"
      ),
    [entries]
  );

  // ── Render ──────────────────────────────────────────────────────────────────
  return (
    <div className="space-y-6 animate-fade-in">
      {/* Page header */}
      <PageHeader
        title="Quản lý điện nước"
        description="Theo dõi chỉ số điện và nước theo từng phòng mỗi tháng"
        action={
          <div className="flex items-center gap-2">
            {meterMode === "IOT" ? <IotHealthBadge /> : null}
            {meterMode === "MANUAL" && (
              <Button variant="outline" className="rounded-xl h-11 text-[15px] font-semibold btn-press tap-target" onClick={() => setBulkOpen(true)}>
                <LayoutList className="mr-2 h-4 w-4" />
                Nhập hàng loạt
              </Button>
            )}
            <Button className="rounded-xl h-11 text-[15px] font-semibold btn-press tap-target" onClick={handleOpenCreate}>
              <Plus className="mr-2 h-4 w-4" />
              {meterMode === "IOT" ? "Khởi tạo chỉ số đầu" : "Thêm chỉ số"}
            </Button>
          </div>
        }
      />

      <div className="flex flex-col sm:flex-row sm:items-center gap-3">
        <div className="text-sm font-medium">Chế độ ghi chỉ số</div>
        {isAdmin() ? (
          <Select
            value={meterMode}
            onValueChange={(value) => handleMeterModeChange(value as "MANUAL" | "IOT")}
            disabled={updateMeterMode.isPending}
          >
            <SelectTrigger className="rounded-xl h-11 sm:w-[220px]">
              <SelectValue placeholder="Chọn chế độ" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="MANUAL">Nhập tay / Excel</SelectItem>
              <SelectItem value="IOT">IoT tự động</SelectItem>
            </SelectContent>
          </Select>
        ) : (
          <Badge variant="secondary" className="rounded-xl">
            {meterMode === "IOT" ? "IoT tự động (do admin cấu hình)" : "Nhập tay / Excel (do admin cấu hình)"}
          </Badge>
        )}
      </div>

      {/* Realtime device status per room */}
      {meterMode === "IOT" ? <RealtimeRoomStatus /> : null}

      {pendingIotReadings.length > 0 ? (
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Chỉ số IoT chờ xác nhận</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {pendingIotReadings.map((entry) => (
              <div
                key={entry.id}
                className="flex flex-col gap-2 rounded-lg border p-3 sm:flex-row sm:items-center sm:justify-between"
              >
                <div className="text-sm">
                  <div className="font-medium">
                    Phòng {getRoomNumber(entry.room_id)} - {entry.month}/{entry.year}
                  </div>
                  <div className="text-muted-foreground">
                    Điện {entry.electric_start} → {entry.electric_end}; Nước {entry.water_start} → {entry.water_end}
                  </div>
                </div>
                <Button
                  size="sm"
                  className="rounded-xl"
                  disabled={confirmIotMutation.isPending}
                  onClick={() =>
                    confirmIotMutation.mutate(entry.id, {
                      onSuccess: () => toast.success("Đã xác nhận chỉ số"),
                      onError: (err: Error) => toast.error(err.message ?? "Xác nhận thất bại"),
                    })
                  }
                >
                  <CheckCircle2 className="mr-2 h-4 w-4" />
                  Xác nhận đúng
                </Button>
              </div>
            ))}
          </CardContent>
        </Card>
      ) : null}

      {/* Filter bar */}
      <div className="flex flex-col sm:flex-row gap-3">
        {/* Month filter */}
        <Select value={filterMonth} onValueChange={handleFilterMonthChange}>
          <SelectTrigger className="rounded-xl h-11 sm:w-[160px]">
            <SelectValue placeholder="Chọn tháng" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">Tất cả tháng</SelectItem>
            {MONTHS.map((m) => (
              <SelectItem key={m.value} value={m.value}>
                {m.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        {/* Year filter */}
        <Input
          type="number"
          placeholder="Năm"
          value={filterYear}
          onChange={(e) => {
            setFilterYear(e.target.value);
            setPage(1);
          }}
          className="rounded-xl h-11 text-[15px] sm:w-[110px]"
          min={2000}
          max={2100}
        />

        {/* Room filter */}
        <Select value={filterRoomId} onValueChange={handleFilterRoomChange}>
          <SelectTrigger className="rounded-xl h-11 sm:w-[180px]">
            <SelectValue placeholder="Tất cả phòng" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">Tất cả phòng</SelectItem>
            {roomsList.map((r) => (
              <SelectItem key={r.room_id} value={String(r.room_id)}>
                {r.room_number}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {/* Data table */}
      <DataTable<SoDienNuocResponse>
        columns={columns}
        data={entries}
        loading={isLoading}
        pagination={pagination}
        onPageChange={(p) => setPage(p)}
        keyExtractor={(r) => r.id}
        emptyMessage="Chưa có chỉ số nào"
      />

      {/* Create / Edit dialog */}
      <UtilityFormDialog
        open={dialogOpen}
        onOpenChange={setDialogOpen}
        editingEntry={editingEntry}
        roomsList={roomsList}
        meterMode={meterMode}
        onSubmit={handleFormSubmit}
        isPending={createMutation.isPending || updateMutation.isPending}
      />

      {/* Bulk input sheet */}
      <BulkEntryDialog
        open={bulkOpen}
        onOpenChange={setBulkOpen}
        roomsList={roomsList}
        onSubmit={handleBulkSubmit}
        onDownloadTemplate={handleDownloadTemplate}
        onImportExcel={handleImportExcel}
        isPending={bulkMutation.isPending}
        isImporting={importExcelMutation.isPending}
      />

      {/* Delete confirm dialog */}
      <ConfirmDialog
        open={deleteOpen}
        onOpenChange={setDeleteOpen}
        title="Xóa chỉ số"
        description={
          deletingEntry
            ? `Bạn có chắc muốn xóa chỉ số điện nước tháng ${deletingEntry.month}/${deletingEntry.year} của phòng ${getRoomNumber(deletingEntry.room_id)} không? Hành động này không thể hoàn tác.`
            : "Bạn có chắc muốn xóa chỉ số này không?"
        }
        onConfirm={() => {
          if (deletingEntry) {
            deleteMutation.mutate(deletingEntry.id, {
              onSuccess: () => {
                toast.success("Xóa chỉ số thành công");
                setDeleteOpen(false);
                setDeletingEntry(null);
              },
              onError: (err: Error) => {
                toast.error(err.message ?? "Xóa chỉ số thất bại");
              },
            });
          }
        }}
        loading={deleteMutation.isPending}
        confirmLabel="Xóa"
        variant="destructive"
      />
    </div>
  );
}
