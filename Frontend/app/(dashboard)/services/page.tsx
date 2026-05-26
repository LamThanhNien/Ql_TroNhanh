"use client";

import { useEffect, useState, useMemo } from "react";
import { toast } from "sonner";
import { Plus, Save } from "lucide-react";

import type {
  ServiceResponse,
  ServiceCreate,
  ServiceUpdate,
} from "@/features/services/types";
import {
  useServices,
  useCreateService,
  useUpdateService,
  useDeleteService,
} from "@/features/services/hooks";
import { useConfig, useUpdateConfig } from "@/features/config/hooks";
import { getServiceColumns } from "@/features/services/components/ServiceColumns";
import { ServiceFormDialog } from "@/features/services/components/ServiceFormDialog";

import { DataTable } from "@/components/shared/DataTable";
import { PageHeader } from "@/components/shared/PageHeader";
import { ConfirmDialog } from "@/components/shared/ConfirmDialog";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

// ─── Main page component ─────────────────────────────────────────────────────

export default function ServicesPage() {
  // Dialog state
  const [dialogOpen, setDialogOpen] = useState(false);
  const [editingService, setEditingService] =
    useState<ServiceResponse | null>(null);

  // Delete confirm state
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deletingService, setDeletingService] =
    useState<ServiceResponse | null>(null);
  const [electricPrice, setElectricPrice] = useState("");
  const [waterPrice, setWaterPrice] = useState("");

  // ── Query ─────────────────────────────────────────────────────────────────────
  const { data: queryData, isLoading } = useServices();
  const DEFAULT_SERVICES = ["Tiền điện", "Tiền nước"];
  const services: ServiceResponse[] = (queryData?.items ?? []).filter(
    (s) => !DEFAULT_SERVICES.includes(s.service_name)
  );
  const { data: config } = useConfig();

  // ── Mutations ────────────────────────────────────────────────────────────────
  const createMutation = useCreateService();
  const updateMutation = useUpdateService();
  const deleteMutation = useDeleteService();
  const updateConfigMutation = useUpdateConfig();

  useEffect(() => {
    if (!config) return;
    setElectricPrice(config.electric_price != null ? String(config.electric_price) : "");
    setWaterPrice(config.water_price != null ? String(config.water_price) : "");
  }, [config]);

  // ── Handlers ─────────────────────────────────────────────────────────────────
  const handleOpenCreate = () => {
    setEditingService(null);
    setDialogOpen(true);
  };

  const handleOpenEdit = (service: ServiceResponse) => {
    setEditingService(service);
    setDialogOpen(true);
  };

  const handleOpenDelete = (service: ServiceResponse) => {
    setDeletingService(service);
    setDeleteOpen(true);
  };

  const handleFormSubmit = (
    payload: ServiceCreate | { id: number; data: ServiceUpdate }
  ) => {
    if ("id" in payload) {
      updateMutation.mutate(payload, {
        onSuccess: () => {
          toast.success("Cập nhật dịch vụ thành công");
          setDialogOpen(false);
        },
        onError: (err: Error) => {
          toast.error(err.message ?? "Cập nhật dịch vụ thất bại");
        },
      });
    } else {
      createMutation.mutate(payload, {
        onSuccess: () => {
          toast.success("Tạo dịch vụ thành công");
          setDialogOpen(false);
        },
        onError: (err: Error) => {
          toast.error(err.message ?? "Tạo dịch vụ thất bại");
        },
      });
    }
  };

  const handleSaveUtilityPrices = () => {
    const electric = Number(electricPrice);
    const water = Number(waterPrice);
    if (isNaN(electric) || electric < 0) {
      toast.error("Giá điện không hợp lệ");
      return;
    }
    if (isNaN(water) || water < 0) {
      toast.error("Giá nước không hợp lệ");
      return;
    }

    updateConfigMutation.mutate(
      { electric_price: electric, water_price: water },
      {
        onSuccess: () => toast.success("Đã cập nhật giá điện nước"),
        onError: (err: Error) => toast.error(err.message ?? "Cập nhật giá điện nước thất bại"),
      }
    );
  };

  // ── Columns (memoised) ────────────────────────────────────────────────────────
  const columns = useMemo(
    () =>
      getServiceColumns({
        onEdit: handleOpenEdit,
        onDelete: handleOpenDelete,
      }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    []
  );

  // ── Render ────────────────────────────────────────────────────────────────────
  return (
    <div className="space-y-6 animate-fade-in">
      {/* Page header */}
      <PageHeader
        title="Quản lý dịch vụ"
        description="Quản lý danh sách dịch vụ và đơn giá"
        action={
          <Button className="rounded-xl h-11 text-[15px] font-semibold btn-press tap-target" onClick={handleOpenCreate}>
            <Plus className="mr-2 h-4 w-4" />
            Thêm dịch vụ
          </Button>
        }
      />

      <Card className="rounded-2xl">
        <CardHeader>
          <CardTitle>Giá điện nước</CardTitle>
          <CardDescription>Thiết lập đơn giá áp dụng khi lập hóa đơn tự động.</CardDescription>
        </CardHeader>
        <CardContent className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <div className="space-y-2">
            <Label htmlFor="electric-price">Giá điện (đ/kWh)</Label>
            <Input
              id="electric-price"
              type="number"
              min={0}
              step="any"
              value={electricPrice}
              onChange={(e) => setElectricPrice(e.target.value)}
              placeholder="3500"
              className="rounded-xl h-11 text-[15px]"
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="water-price">Giá nước (đ/m³)</Label>
            <Input
              id="water-price"
              type="number"
              min={0}
              step="any"
              value={waterPrice}
              onChange={(e) => setWaterPrice(e.target.value)}
              placeholder="15000"
              className="rounded-xl h-11 text-[15px]"
            />
          </div>
          <div className="flex items-end">
            <Button
              onClick={handleSaveUtilityPrices}
              disabled={updateConfigMutation.isPending}
              className="rounded-xl h-11 text-[15px] font-semibold btn-press tap-target w-full sm:w-auto"
            >
              <Save className="mr-2 h-4 w-4" />
              {updateConfigMutation.isPending ? "Đang lưu..." : "Lưu giá"}
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Data table */}
      <DataTable<ServiceResponse>
        columns={columns}
        data={services}
        loading={isLoading}
        keyExtractor={(r) => r.service_id}
        emptyMessage="Chưa có dịch vụ nào"
      />

      {/* Create / Edit dialog */}
      <ServiceFormDialog
        open={dialogOpen}
        onOpenChange={setDialogOpen}
        editingService={editingService}
        onSubmit={handleFormSubmit}
        isPending={createMutation.isPending || updateMutation.isPending}
      />

      {/* Delete confirm dialog */}
      <ConfirmDialog
        open={deleteOpen}
        onOpenChange={setDeleteOpen}
        title="Xóa dịch vụ"
        description={
          deletingService
            ? `Bạn có chắc muốn xóa dịch vụ "${deletingService.service_name}" không? Hành động này không thể hoàn tác.`
            : "Bạn có chắc muốn xóa dịch vụ này không?"
        }
        onConfirm={() => {
          if (deletingService) {
            deleteMutation.mutate(deletingService.service_id, {
              onSuccess: () => {
                toast.success("Xóa dịch vụ thành công");
                setDeleteOpen(false);
                setDeletingService(null);
              },
              onError: (err: Error) => {
                toast.error(err.message ?? "Xóa dịch vụ thất bại");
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
