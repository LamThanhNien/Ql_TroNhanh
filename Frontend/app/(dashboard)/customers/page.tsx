"use client";

import { useState, useMemo } from "react";
import { useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { Plus } from "lucide-react";

import { roomsApi } from "@/features/rooms/api";
import { residenceApi } from "@/features/residence/api";
import type { CustomerResponse, CustomerCreate } from "@/features/customers/types";
import type { RoomResponse } from "@/features/rooms/types";
import type { PaginationMeta } from "@/features/shared/types";
import {
  useCustomers,
  useCreateCustomer,
  useUpdateCustomer,
  useDeleteCustomer,
} from "@/features/customers/hooks";
import { getCustomerColumns } from "@/features/customers/components/CustomerColumns";
import {
  CustomerFormDialog,
  type CustomerFormValues,
} from "@/features/customers/components/CustomerFormDialog";
import { useDebouncedValue } from "@/lib/use-debounced-value";

import { DataTable } from "@/components/shared/DataTable";
import { PageHeader } from "@/components/shared/PageHeader";
import { ConfirmDialog } from "@/components/shared/ConfirmDialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

// ─── Main page component ─────────────────────────────────────────────────────

export default function CustomersPage() {
  const router = useRouter();
  const queryClient = useQueryClient();

  // Filter / pagination state
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");

  // Dialog state
  const [dialogOpen, setDialogOpen] = useState(false);
  const [editingCustomer, setEditingCustomer] =
    useState<CustomerResponse | null>(null);

  // Delete confirmation state
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deletingCustomer, setDeletingCustomer] =
    useState<CustomerResponse | null>(null);

  // ── Queries ──────────────────────────────────────────────────────────────────
  const debouncedSearch = useDebouncedValue(search.trim(), 300);
  const filters = {
    page,
    page_size: 10,
    include: "ct01",
    ...(debouncedSearch ? { search: debouncedSearch } : {}),
  };

  const { data: customersData, isLoading } = useCustomers(filters);
  const customers: CustomerResponse[] = customersData?.items ?? [];
  const pagination: PaginationMeta | null = customersData?.pagination ?? null;

  // Fetch rooms for auto-contract select (only when creating)
  const { data: roomsData } = useQuery({
    queryKey: ["rooms-list-for-customer"],
    queryFn: async () => {
      const res = await roomsApi.list({ page_size: 200, status: 0 });
      return res.data;
    },
    enabled: dialogOpen && !editingCustomer,
    staleTime: 60_000,
  });

  const availableRooms: RoomResponse[] =
    (roomsData?.data as RoomResponse[]) ?? [];

  const createCt01Mutation = useMutation({
    mutationFn: async ({
      customer,
      roomId,
      contractId,
    }: {
      customer: CustomerResponse;
      roomId: number;
      contractId: number;
    }) => {
      const created = await residenceApi.create({
        room_id: roomId,
        contract_id: contractId,
      });
      const payload = created.data.data as { declaration_id: number } | null;
      if (!payload?.declaration_id) {
        throw new Error("Không nhận được declaration_id từ máy chủ");
      }
      const declarationId = payload.declaration_id;
      await residenceApi.addOccupant(declarationId, {
        customer_id: customer.customer_id,
      });
      return declarationId;
    },
    onSuccess: (declarationId) => {
      queryClient.invalidateQueries({ queryKey: ["customers"] });
      toast.success("Đã tạo tờ khai CT01 nháp — mở để hoàn tất");
      router.push(`/residence/${declarationId}`);
    },
    onError: (err: Error) => {
      toast.error(err.message ?? "Không thể tạo tờ khai");
    },
  });

  // ── Mutations ────────────────────────────────────────────────────────────────
  const createMutation = useCreateCustomer();
  const updateMutation = useUpdateCustomer();
  const deleteMutation = useDeleteCustomer();

  // ── Handlers ─────────────────────────────────────────────────────────────────
  const handleOpenCreate = () => {
    setEditingCustomer(null);
    setDialogOpen(true);
  };

  const handleOpenEdit = (customer: CustomerResponse) => {
    setEditingCustomer(customer);
    setDialogOpen(true);
  };

  const handleOpenDelete = (customer: CustomerResponse) => {
    setDeletingCustomer(customer);
    setDeleteOpen(true);
  };

  const handleSubmit = (values: CustomerFormValues) => {
    if (!editingCustomer && !values.phone?.trim()) {
      toast.error("Khách thuê cần có số điện thoại để tạo tài khoản mặc định");
      return;
    }

    const basePayload = {
      full_name: values.full_name,
      ...(values.phone?.trim() ? { phone: values.phone.trim() } : {}),
      ...(values.email?.trim() ? { email: values.email.trim() } : {}),
      ...(values.cccd?.trim() ? { cccd: values.cccd.trim() } : {}),
      ...(values.date_of_birth?.trim()
        ? { date_of_birth: values.date_of_birth.trim() }
        : {}),
      ...(values.gender?.trim() ? { gender: values.gender.trim() } : {}),
      ...(values.place_of_origin?.trim()
        ? { place_of_origin: values.place_of_origin.trim() }
        : {}),
      ...(values.permanent_address?.trim()
        ? { permanent_address: values.permanent_address.trim() }
        : {}),
    };

    if (editingCustomer) {
      updateMutation.mutate(
        { id: editingCustomer.customer_id, data: basePayload },
        {
          onSuccess: () => {
            toast.success("Cập nhật khách thuê thành công");
            setDialogOpen(false);
          },
          onError: (err: Error) => {
            toast.error(err.message ?? "Cập nhật khách thuê thất bại");
          },
        }
      );
    } else {
      const createPayload: CustomerCreate = { ...basePayload };

      if (values.auto_contract && values.contract) {
        createPayload.auto_contract = {
          room_id: Number(values.contract.room_id),
          start_date: values.contract.start_date ?? "",
          end_date: values.contract.end_date ?? "",
          ...(values.contract.deposit?.trim()
            ? { deposit: Number(values.contract.deposit) }
            : {}),
        };
      }

      createMutation.mutate(createPayload, {
        onSuccess: () => {
          toast.success("Tạo khách thuê thành công");
          setDialogOpen(false);
        },
        onError: (err: Error) => {
          toast.error(err.message ?? "Tạo khách thuê thất bại");
        },
      });
    }
  };

  const handleSearchChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setSearch(e.target.value);
    setPage(1);
  };

  const isMutating = createMutation.isPending || updateMutation.isPending;

  // ── Columns (memoised) ─────────────────────────────────────────────────────
  const columns = useMemo(
    () =>
      getCustomerColumns({
        onEdit: handleOpenEdit,
        onDelete: handleOpenDelete,
        onCreateCt01: (customer, ctx) =>
          createCt01Mutation.mutate({
            customer,
            roomId: ctx.roomId,
            contractId: ctx.contractId,
          }),
        isCreatingCt01: createCt01Mutation.isPending,
      }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [createCt01Mutation.isPending]
  );

  // ── Render ──────────────────────────────────────────────────────────────────
  return (
    <div className="space-y-6 animate-fade-in">
      <PageHeader
        title="Quản lý khách thuê"
        description="Quản lý danh sách khách thuê và thông tin cá nhân"
        action={
          <Button className="rounded-xl h-11 text-[15px] font-semibold btn-press tap-target" onClick={handleOpenCreate}>
            <Plus className="mr-2 h-4 w-4" />
            Thêm khách
          </Button>
        }
      />

      <div className="flex flex-col sm:flex-row gap-3">
        <Input
          placeholder="Tìm kiếm tên, điện thoại, email, CCCD..."
          value={search}
          onChange={handleSearchChange}
          className="rounded-xl h-11 text-[15px] sm:max-w-sm"
        />
      </div>

      <DataTable<CustomerResponse>
        columns={columns}
        data={customers}
        loading={isLoading}
        pagination={pagination}
        onPageChange={(p) => setPage(p)}
        keyExtractor={(r) => r.customer_id}
        emptyMessage="Chưa có khách thuê nào"
      />

      <CustomerFormDialog
        open={dialogOpen}
        onOpenChange={setDialogOpen}
        editingCustomer={editingCustomer}
        rooms={availableRooms}
        onSuccess={handleSubmit}
        isMutating={isMutating}
      />

      <ConfirmDialog
        open={deleteOpen}
        onOpenChange={setDeleteOpen}
        title="Xóa khách thuê"
        description={
          deletingCustomer
            ? `Bạn có chắc muốn xóa khách thuê "${deletingCustomer.full_name}" không? Hành động này không thể hoàn tác.`
            : "Bạn có chắc muốn xóa khách thuê này không?"
        }
        onConfirm={() => {
          if (deletingCustomer) {
            deleteMutation.mutate(deletingCustomer.customer_id, {
              onSuccess: () => {
                toast.success("Xóa khách thuê thành công");
                setDeleteOpen(false);
                setDeletingCustomer(null);
              },
              onError: (err: Error) => {
                toast.error(err.message ?? "Xóa khách thuê thất bại");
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
