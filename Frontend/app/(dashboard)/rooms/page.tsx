"use client";

import { useState, useMemo } from "react";
import { toast } from "sonner";
import { Plus, User } from "lucide-react";

import type { RoomResponse, RoomCreate, RoomUpdate } from "@/features/rooms/types";
import {
  useRooms,
  useCreateRoom,
  useUpdateRoom,
  useDeleteRoom,
  useUpdateRoomStatus,
  useRoomTenants,
} from "@/features/rooms/hooks";
import { getRoomColumns } from "@/features/rooms/components/RoomColumns";
import { RoomFormDialog } from "@/features/rooms/components/RoomFormDialog";
import { useDebouncedValue } from "@/lib/use-debounced-value";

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

// ─── Status filter options ──────────────────────────────────────────────────────

const STATUS_OPTIONS = [
  { value: "all", label: "Tất cả trạng thái" },
  { value: "0", label: "Trống" },
  { value: "1", label: "Đang thuê" },
  { value: "2", label: "Đang sửa" },
] as const;

// ─── Main page component ─────────────────────────────────────────────────────

export default function RoomsPage() {
  // Filter / pagination state
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<string>("all");

  // Dialog state
  const [dialogOpen, setDialogOpen] = useState(false);
  const [editingRoom, setEditingRoom] = useState<RoomResponse | null>(null);

  // Delete confirmation state
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deletingRoom, setDeletingRoom] = useState<RoomResponse | null>(null);

  // ── Query ─────────────────────────────────────────────────────────────────────
  const debouncedSearch = useDebouncedValue(search.trim(), 300);
  const filters = {
    page,
    page_size: 10,
    include: "status",
    ...(debouncedSearch ? { search: debouncedSearch } : {}),
    ...(statusFilter !== "all" ? { status: Number(statusFilter) } : {}),
  };

  const { data: queryData, isLoading } = useRooms(filters);
  const rooms: RoomResponse[] = queryData?.items ?? [];
  const pagination = queryData?.pagination ?? null;

  // ── Tenants per room (multi-tenant expand) ────────────────────────────────
  // Lazy-loaded from `/rooms/{id}/tenants` only when the row is expanded.
  const renderRoomTenants = (room: RoomResponse): React.ReactNode | null => (
    <RoomTenantsPanel roomId={room.room_id} />
  );

  // ── Mutations ─────────────────────────────────────────────────────────────────
  const createMutation = useCreateRoom();
  const updateMutation = useUpdateRoom();
  const deleteMutation = useDeleteRoom();
  const updateStatusMutation = useUpdateRoomStatus();

  // ── Handlers ──────────────────────────────────────────────────────────────────
  const handleOpenCreate = () => {
    setEditingRoom(null);
    setDialogOpen(true);
  };

  const handleOpenEdit = (room: RoomResponse) => {
    setEditingRoom(room);
    setDialogOpen(true);
  };

  const handleOpenDelete = (room: RoomResponse) => {
    setDeletingRoom(room);
    setDeleteOpen(true);
  };

  const handleFormSubmit = (
    payload: RoomCreate | { id: number; data: RoomUpdate }
  ) => {
    if ("id" in payload) {
      return updateMutation.mutateAsync(payload).then((response) => response.data.data as RoomResponse);
    }

    return createMutation.mutateAsync(payload).then((response) => response.data.data as RoomResponse);
  };

  const handleStatusChange = (room: RoomResponse, status: number) => {
    if (room.status === status) return;
    updateStatusMutation.mutate(
      { id: room.room_id, status },
      {
        onSuccess: () => toast.success("Cập nhật trạng thái thành công"),
        onError: (err: Error) =>
          toast.error(err.message ?? "Cập nhật trạng thái thất bại"),
      }
    );
  };

  const handleSearchChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setSearch(e.target.value);
    setPage(1);
  };

  const handleStatusFilterChange = (value: string) => {
    setStatusFilter(value);
    setPage(1);
  };

  // ── Columns (memoised) ────────────────────────────────────────────────────────
  const columns = useMemo(
    () =>
      getRoomColumns({
        onEdit: handleOpenEdit,
        onDelete: handleOpenDelete,
        onStatusChange: handleStatusChange,
        isStatusChangePending: updateStatusMutation.isPending,
      }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [updateStatusMutation.isPending]
  );

  // ── Render ────────────────────────────────────────────────────────────────────
  return (
    <div className="space-y-6 animate-fade-in">
      {/* Page header */}
      <PageHeader
        title="Quản lý phòng trọ"
        description="Quản lý danh sách phòng, trạng thái và thông tin chi tiết"
        action={
          <Button className="rounded-xl h-11 text-[15px] font-semibold btn-press tap-target" onClick={handleOpenCreate}>
            <Plus className="mr-2 h-4 w-4" />
            Thêm phòng
          </Button>
        }
      />

      {/* Filter bar */}
      <div className="flex flex-col sm:flex-row gap-3">
        <Input
          placeholder="Tìm kiếm số phòng..."
          value={search}
          onChange={handleSearchChange}
          className="rounded-xl h-11 text-[15px] sm:max-w-xs"
        />
        <Select value={statusFilter} onValueChange={handleStatusFilterChange}>
          <SelectTrigger className="rounded-xl h-11 sm:w-[200px]">
            <SelectValue placeholder="Trạng thái" />
          </SelectTrigger>
          <SelectContent>
            {STATUS_OPTIONS.map((opt) => (
              <SelectItem key={opt.value} value={opt.value}>
                {opt.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {/* Data table */}
      <DataTable<RoomResponse>
        columns={columns}
        data={rooms}
        loading={isLoading}
        pagination={pagination}
        onPageChange={(p) => setPage(p)}
        keyExtractor={(r) => r.room_id}
        renderExpanded={renderRoomTenants}
      />

      {/* Create / Edit dialog */}
      <RoomFormDialog
        open={dialogOpen}
        onOpenChange={setDialogOpen}
        editingRoom={editingRoom}
        onSubmit={handleFormSubmit}
        isPending={createMutation.isPending || updateMutation.isPending}
      />

      {/* Delete confirm dialog */}
      <ConfirmDialog
        open={deleteOpen}
        onOpenChange={setDeleteOpen}
        title="Xóa phòng"
        description={
          deletingRoom
            ? `Bạn có chắc muốn xóa phòng "${deletingRoom.room_number}" không? Hành động này không thể hoàn tác.`
            : "Bạn có chắc muốn xóa phòng này không?"
        }
        onConfirm={() => {
          if (deletingRoom) {
            deleteMutation.mutate(deletingRoom.room_id, {
              onSuccess: () => {
                toast.success("Xóa phòng thành công");
                setDeleteOpen(false);
                setDeletingRoom(null);
              },
              onError: (err: Error) => {
                toast.error(err.message ?? "Xóa phòng thất bại");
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

// ─── Lazy tenants panel ────────────────────────────────────────────────────────
// DataTable mounts this only after the row is expanded, so the request is
// scoped to the user's actual interest.
function RoomTenantsPanel({ roomId }: { roomId: number }) {
  const { data, isLoading, isError } = useRoomTenants(roomId);

  if (isLoading) {
    return (
      <p className="text-[13px] text-muted-foreground">Đang tải danh sách...</p>
    );
  }
  if (isError) {
    return (
      <p className="text-[13px] text-destructive">Không tải được danh sách người thuê.</p>
    );
  }
  const list = data ?? [];
  if (list.length <= 1) {
    return (
      <p className="text-[13px] text-muted-foreground">
        Phòng này chỉ có một người thuê.
      </p>
    );
  }
  return (
    <div className="space-y-2">
      <p className="text-[13px] font-semibold text-muted-foreground">
        Người thuê trong phòng ({list.length})
      </p>
      <div className="grid gap-2 md:grid-cols-2">
        {list.map((t) => (
          <div
            key={t.contract_id}
            className="flex items-center gap-3 rounded-xl border bg-background p-3"
          >
            <div className="flex h-9 w-9 items-center justify-center rounded-full bg-muted">
              <User className="h-4 w-4 text-muted-foreground" />
            </div>
            <div className="min-w-0 flex-1">
              <p className="truncate text-[14px] font-medium">{t.full_name}</p>
              <p className="truncate text-[12px] text-muted-foreground">
                {t.phone || "—"}
                {t.cccd ? ` · CCCD ${t.cccd}` : ""}
              </p>
            </div>
            <span className="shrink-0 rounded-full bg-muted px-2 py-0.5 text-[11px] text-muted-foreground">
              HĐ #{t.contract_id}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
