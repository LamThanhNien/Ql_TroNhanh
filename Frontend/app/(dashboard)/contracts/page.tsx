"use client";

import { useState, useMemo } from "react";
import { toast } from "sonner";
import { Plus } from "lucide-react";

import type { ContractResponse } from "@/features/contracts/types";
import type { RoomResponse } from "@/features/rooms/types";
import type { CustomerResponse } from "@/features/customers/types";
import {
  useContracts,
  useTerminateContract,
  useRenewContract,
  useCancelContract,
  useDeleteContract,
  useSignContract,
  useVerifySignature,
  useResendOtp,
  useAutoSignContract,
} from "@/features/contracts/hooks";
import { useLandlordProfile } from "@/features/landlord-profile/hooks";
import { useRooms } from "@/features/rooms/hooks";
import { useCustomers } from "@/features/customers/hooks";
import { getContractColumns } from "@/features/contracts/components/ContractColumns";
import { ContractFormDialog } from "@/features/contracts/components/ContractFormDialog";
import { RenewDialog } from "@/features/contracts/components/RenewDialog";
import { ContractSignFlow } from "@/features/contracts/components/ContractSignFlow";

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
  { value: "0", label: "Bản nháp" },
  { value: "1", label: "Chủ trọ đã ký" },
  { value: "2", label: "Hiệu lực" },
  { value: "3", label: "Đã kết thúc" },
  { value: "4", label: "Đã hủy" },
] as const;

// ─── Main page component ─────────────────────────────────────────────────────

export default function ContractsPage() {
  // Filter / pagination state
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<string>("all");

  // Create / Edit dialog state
  const [dialogOpen, setDialogOpen] = useState(false);
  const [editingContract, setEditingContract] =
    useState<ContractResponse | null>(null);

  // Renew dialog state
  const [renewOpen, setRenewOpen] = useState(false);
  const [renewingContract, setRenewingContract] =
    useState<ContractResponse | null>(null);

  // Terminate confirm state
  const [terminateOpen, setTerminateOpen] = useState(false);
  const [terminatingContract, setTerminatingContract] =
    useState<ContractResponse | null>(null);

  // Cancel confirm state
  const [cancelOpen, setCancelOpen] = useState(false);
  const [cancellingContract, setCancellingContract] =
    useState<ContractResponse | null>(null);

  // Delete confirm state
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deletingContract, setDeletingContract] =
    useState<ContractResponse | null>(null);

  // Sign flow state
  const [signOpen, setSignOpen] = useState(false);
  const [signingContract, setSigningContract] =
    useState<ContractResponse | null>(null);
  const [signStartAtOtp, setSignStartAtOtp] = useState(false);

  // Landlord profile (to check for saved signature)
  const { data: landlordProfile } = useLandlordProfile();
  const hasLandlordSignature = landlordProfile?.has_signature ?? false;

  // ── Queries ─────────────────────────────────────────────────────────────────
  const filters = {
    page,
    page_size: 10,
    ...(search.trim() ? { search: search.trim() } : {}),
    ...(statusFilter !== "all" ? { status: Number(statusFilter) } : {}),
  };

  const { data: queryData, isLoading } = useContracts(filters);
  const contracts = queryData?.items ?? [];
  const pagination = queryData?.pagination ?? null;

  // Rooms & customers for create dialog (lazy-loaded when dialog opens)
  const { data: roomsData } = useRooms(
    { page_size: 500, status: 0 },
  );
  const { data: customersData } = useCustomers(
    { page_size: 500 },
  );
  const roomsList: RoomResponse[] = roomsData?.items ?? [];
  const customersList: CustomerResponse[] = customersData?.items ?? [];

  // ── Mutations ───────────────────────────────────────────────────────────────
  const terminateMutation = useTerminateContract();
  const renewMutation = useRenewContract();
  const cancelMutation = useCancelContract();
  const deleteMutation = useDeleteContract();
  const signMutation = useSignContract();
  const verifyMutation = useVerifySignature();
  const resendMutation = useResendOtp();
  const autoSignMutation = useAutoSignContract();

  // ── Handlers ────────────────────────────────────────────────────────────────
  const handleOpenCreate = () => {
    setEditingContract(null);
    setDialogOpen(true);
  };

  const handleOpenEdit = (contract: ContractResponse) => {
    setEditingContract(contract);
    setDialogOpen(true);
  };

  const handleOpenRenew = (contract: ContractResponse) => {
    setRenewingContract(contract);
    setRenewOpen(true);
  };

  const handleOpenTerminate = (contract: ContractResponse) => {
    setTerminatingContract(contract);
    setTerminateOpen(true);
  };

  const handleOpenCancel = (contract: ContractResponse) => {
    setCancellingContract(contract);
    setCancelOpen(true);
  };

  const handleOpenDelete = (contract: ContractResponse) => {
    setDeletingContract(contract);
    setDeleteOpen(true);
  };

  const handleOpenSign = (contract: ContractResponse) => {
    // If landlord has saved signature and contract is Draft (landlord's turn to sign),
    // auto-sign using saved signature instead of opening the sign flow
    if (hasLandlordSignature && contract.status === 0) {
      autoSignMutation.mutate(contract.contract_id, {
        onSuccess: () => {
          toast.success("Đã tự động ký bằng chữ ký lưu trữ. Vui lòng xác thực OTP.");
          setSignStartAtOtp(true);
          setSigningContract(contract);
          setSignOpen(true);
        },
        onError: (err: Error) => {
          toast.error(err.message ?? "Tự động ký thất bại");
          setSignStartAtOtp(false);
          setSigningContract(contract);
          setSignOpen(true);
        },
      });
      return;
    }
    setSignStartAtOtp(false);
    setSigningContract(contract);
    setSignOpen(true);
  };

  const handleSign = async (contractId: number, signatureImage: string) => {
    await signMutation.mutateAsync({ id: contractId, signatureImage });
    toast.success("Đã gửi mã OTP xác thực");
  };

  const handleVerifySignature = async (contractId: number, otpCode: string) => {
    await verifyMutation.mutateAsync({ id: contractId, otpCode });
    toast.success("Xác thực chữ ký thành công");
  };

  const handleResendOtp = async (contractId: number) => {
    await resendMutation.mutateAsync(contractId);
    toast.success("Đã gửi lại mã OTP");
  };

  const handleRenewSubmit = (values: {
    new_end_date: string;
    new_price?: number;
    note?: string;
  }) => {
    if (!renewingContract) return;
    renewMutation.mutate(
      { id: renewingContract.contract_id, data: values },
      {
        onSuccess: () => {
          toast.success("Gia hạn hợp đồng thành công");
          setRenewOpen(false);
          setRenewingContract(null);
        },
        onError: (err: Error) => {
          toast.error(err.message ?? "Gia hạn hợp đồng thất bại");
        },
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

  // ── Columns (memoised) ──────────────────────────────────────────────────────
  const columns = useMemo(
    () =>
      getContractColumns({
        onEdit: handleOpenEdit,
        onDelete: handleOpenDelete,
        onRenew: handleOpenRenew,
        onTerminate: handleOpenTerminate,
        onCancel: handleOpenCancel,
        onSign: handleOpenSign,
        hasLandlordSignature,
      }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [hasLandlordSignature]
  );

  // ── Render ──────────────────────────────────────────────────────────────────
  return (
    <div className="space-y-6 animate-fade-in">
      {/* Page header */}
      <PageHeader
        title="Quản lý hợp đồng"
        description="Quản lý danh sách hợp đồng thuê phòng"
        action={
          <Button className="rounded-xl h-11 text-[15px] font-semibold btn-press tap-target" onClick={handleOpenCreate}>
            <Plus className="mr-2 h-4 w-4" />
            Thêm hợp đồng
          </Button>
        }
      />

      {/* Filter bar */}
      <div className="flex flex-col sm:flex-row gap-3">
        <Input
          placeholder="Tìm kiếm hợp đồng..."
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
      <DataTable<ContractResponse>
        columns={columns}
        data={contracts}
        loading={isLoading}
        pagination={pagination}
        onPageChange={(p) => setPage(p)}
        keyExtractor={(r) => r.contract_id}
        emptyMessage="Chưa có hợp đồng nào"
      />

      {/* Create / Edit dialog */}
      <ContractFormDialog
        open={dialogOpen}
        onOpenChange={setDialogOpen}
        editingContract={editingContract}
        rooms={roomsList}
        customers={customersList}
        onSuccess={(msg) => {
          toast.success(msg);
          setDialogOpen(false);
        }}
        onError={(msg) => toast.error(msg)}
      />

      {/* Renew dialog */}
      <RenewDialog
        open={renewOpen}
        onOpenChange={setRenewOpen}
        contract={renewingContract}
        onSubmit={handleRenewSubmit}
        isPending={renewMutation.isPending}
      />

      {/* Terminate confirm dialog */}
      <ConfirmDialog
        open={terminateOpen}
        onOpenChange={setTerminateOpen}
        title="Kết thúc hợp đồng"
        description={
          terminatingContract
            ? `Bạn có chắc muốn kết thúc hợp đồng #${terminatingContract.contract_id} không? Hành động này không thể hoàn tác.`
            : "Bạn có chắc muốn kết thúc hợp đồng này không?"
        }
        onConfirm={() => {
          if (terminatingContract)
            terminateMutation.mutate(terminatingContract.contract_id, {
              onSuccess: () => {
                toast.success("Kết thúc hợp đồng thành công");
                setTerminateOpen(false);
                setTerminatingContract(null);
              },
              onError: (err: Error) =>
                toast.error(err.message ?? "Kết thúc hợp đồng thất bại"),
            });
        }}
        loading={terminateMutation.isPending}
        confirmLabel="Kết thúc"
        variant="destructive"
      />

      {/* Cancel confirm dialog */}
      <ConfirmDialog
        open={cancelOpen}
        onOpenChange={setCancelOpen}
        title="Hủy hợp đồng"
        description={
          cancellingContract
            ? `Bạn có chắc muốn hủy hợp đồng #${cancellingContract.contract_id} không? Hành động này không thể hoàn tác.`
            : "Bạn có chắc muốn hủy hợp đồng này không?"
        }
        onConfirm={() => {
          if (cancellingContract)
            cancelMutation.mutate(cancellingContract.contract_id, {
              onSuccess: () => {
                toast.success("Hủy hợp đồng thành công");
                setCancelOpen(false);
                setCancellingContract(null);
              },
              onError: (err: Error) =>
                toast.error(err.message ?? "Hủy hợp đồng thất bại"),
            });
        }}
        loading={cancelMutation.isPending}
        confirmLabel="Hủy hợp đồng"
        variant="destructive"
      />

      {/* Sign flow dialog */}
      {signingContract && (
        <ContractSignFlow
          open={signOpen}
          onOpenChange={(v) => {
            setSignOpen(v);
            if (!v) {
              setSigningContract(null);
              setSignStartAtOtp(false);
            }
          }}
          contractId={signingContract.contract_id}
          onSign={handleSign}
          onVerify={handleVerifySignature}
          onResend={handleResendOtp}
          isSignPending={signMutation.isPending}
          isVerifyPending={verifyMutation.isPending}
          isResendPending={resendMutation.isPending}
          startAtOtp={signStartAtOtp}
        />
      )}

      {/* Delete confirm dialog */}
      <ConfirmDialog
        open={deleteOpen}
        onOpenChange={setDeleteOpen}
        title="Xóa hợp đồng"
        description={
          deletingContract
            ? `Bạn có chắc muốn xóa hợp đồng #${deletingContract.contract_id} không? Hành động này không thể hoàn tác.`
            : "Bạn có chắc muốn xóa hợp đồng này không?"
        }
        onConfirm={() => {
          if (deletingContract)
            deleteMutation.mutate(deletingContract.contract_id, {
              onSuccess: () => {
                toast.success("Xóa hợp đồng thành công");
                setDeleteOpen(false);
                setDeletingContract(null);
              },
              onError: (err: Error) =>
                toast.error(err.message ?? "Xóa hợp đồng thất bại"),
            });
        }}
        loading={deleteMutation.isPending}
        confirmLabel="Xóa"
        variant="destructive"
      />
    </div>
  );
}
