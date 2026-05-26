"use client";

import { useState, useMemo } from "react";
import { toast } from "sonner";

import type { RequestResponse } from "@/features/requests/types";
import { useRequests, useUpdateRequestStatus } from "@/features/requests/hooks";
import { getRequestColumns } from "@/features/requests/components/RequestColumns";
import { RequestStatusDialog } from "@/features/requests/components/RequestStatusDialog";
import { RequestDetailSheet } from "@/features/requests/components/RequestDetailSheet";

import { DataTable } from "@/components/shared/DataTable";
import { PageHeader } from "@/components/shared/PageHeader";

import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

// ─── Constants ──────────────────────────────────────────────────────────────────

const STATUS_OPTIONS = [
  { value: "all", label: "Tất cả trạng thái" },
  { value: "0", label: "Chờ xử lý" },
  { value: "1", label: "Đang xử lý" },
  { value: "2", label: "Hoàn thành" },
  { value: "3", label: "Từ chối" },
] as const;

// ─── Main page component ────────────────────────────────────────────────────────

export default function RequestsPage() {
  // Filter / pagination state
  const [page, setPage] = useState(1);
  const [filterStatus, setFilterStatus] = useState<string>("all");

  // Update status dialog state
  const [updateOpen, setUpdateOpen] = useState(false);
  const [updatingRequest, setUpdatingRequest] = useState<RequestResponse | null>(null);

  // View sheet state
  const [viewOpen, setViewOpen] = useState(false);
  const [viewingRequest, setViewingRequest] = useState<RequestResponse | null>(null);

  // ── Query ─────────────────────────────────────────────────────────────────────
  const filters = {
    page,
    page_size: 10,
    ...(filterStatus !== "all" ? { status: Number(filterStatus) } : {}),
  };

  const { data: queryData, isLoading } = useRequests(filters);
  const requests = queryData?.items ?? [];
  const pagination = queryData?.pagination ?? null;

  // ── Mutations ─────────────────────────────────────────────────────────────────
  const updateStatusMutation = useUpdateRequestStatus();

  // ── Handlers ──────────────────────────────────────────────────────────────────
  const handleOpenUpdate = (req: RequestResponse) => {
    setUpdatingRequest(req);
    setUpdateOpen(true);
  };

  const handleOpenView = (req: RequestResponse) => {
    setViewingRequest(req);
    setViewOpen(true);
  };

  const handleUpdateSubmit = (data: {
    id: number;
    status: number;
    response?: string;
  }) => {
    updateStatusMutation.mutate(
      {
        id: data.id,
        data: {
          status: data.status,
          ...(data.response ? { response: data.response } : {}),
        },
      },
      {
        onSuccess: () => {
          toast.success("Cập nhật trạng thái thành công");
          setUpdateOpen(false);
          setUpdatingRequest(null);
        },
        onError: (err: Error) => {
          toast.error(err.message ?? "Cập nhật trạng thái thất bại");
        },
      }
    );
  };

  // ── Columns (memoised) ────────────────────────────────────────────────────────
  const columns = useMemo(
    () =>
      getRequestColumns({
        onView: handleOpenView,
        onUpdateStatus: handleOpenUpdate,
      }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    []
  );

  // ── Render ────────────────────────────────────────────────────────────────────
  return (
    <div className="space-y-6 animate-fade-in">
      {/* Page header */}
      <PageHeader
        title="Quản lý yêu cầu"
        description="Xử lý các yêu cầu từ khách thuê phòng"
      />

      {/* Filter bar */}
      <div className="flex flex-col sm:flex-row gap-3">
        <Select
          value={filterStatus}
          onValueChange={(v) => {
            setFilterStatus(v);
            setPage(1);
          }}
        >
          <SelectTrigger className="rounded-xl h-11 sm:w-[220px]">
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
      <DataTable<RequestResponse>
        columns={columns}
        data={requests}
        loading={isLoading}
        pagination={pagination}
        onPageChange={(p) => setPage(p)}
        keyExtractor={(r) => r.request_id}
        emptyMessage="Không có yêu cầu nào"
      />

      {/* Update status dialog */}
      <RequestStatusDialog
        open={updateOpen}
        onOpenChange={setUpdateOpen}
        request={updatingRequest}
        onSubmit={handleUpdateSubmit}
        isPending={updateStatusMutation.isPending}
      />

      {/* View detail sheet */}
      <RequestDetailSheet
        open={viewOpen}
        onOpenChange={setViewOpen}
        request={viewingRequest}
      />
    </div>
  );
}
