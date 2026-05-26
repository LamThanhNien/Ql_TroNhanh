"use client";

import { useEffect, useState, useMemo } from "react";
import { useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { Plus } from "lucide-react";

import { useAuth } from "@/lib/auth";

import type { AccountResponse } from "@/features/accounts/types";
import {
  useAccounts,
  useCreateAccount,
  useUpdateAccount,
  useUpdateAccountStatus,
  useToggleAccountIot,
} from "@/features/accounts/hooks";
import { useLandlordProfile } from "@/features/landlord-profile/hooks";
import { getAccountColumns } from "@/features/accounts/components/AccountColumns";
import {
  AccountFormDialog,
  type CreateFormValues,
  type EditFormValues,
} from "@/features/accounts/components/AccountFormDialog";
import { adminApi, type AdminStats } from "@/features/admin/api";
import { setAccessToken } from "@/lib/api";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { DataTable } from "@/components/shared/DataTable";
import { PageHeader } from "@/components/shared/PageHeader";

import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";

// ─── Role filter options ────────────────────────────────────────────────────────

const ROLE_OPTIONS = [
  { value: "0", label: "Quản trị viên" },
  { value: "1", label: "Chủ trọ" },
  { value: "2", label: "Khách thuê" },
] as const;

// ─── Main component ─────────────────────────────────────────────────────────────

export default function AccountsPage() {
  const { user, setImpersonateToken } = useAuth();
  const router = useRouter();
  const qc = useQueryClient();
  const isAdmin = user?.role === 0;
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [roleFilter, setRoleFilter] = useState<string>("all");

  const [dialogOpen, setDialogOpen] = useState(false);
  const [editingAccount, setEditingAccount] = useState<AccountResponse | null>(
    null
  );

  const [adminStats, setAdminStats] = useState<AdminStats | null>(null);
  const [impersonatePending, setImpersonatePending] = useState(false);

  useEffect(() => {
    if (!isAdmin) {
      setAdminStats(null);
      return;
    }
    adminApi
      .stats()
      .then((r) => setAdminStats(r.data as unknown as AdminStats))
      .catch(() => setAdminStats(null));
  }, [isAdmin]);

  const handleImpersonate = async (account: AccountResponse) => {
    if (account.role !== 1) return;
    setImpersonatePending(true);
    try {
      const res = await adminApi.impersonate(account.account_id);
      const d = res.data as unknown as {
        access_token: string;
        impersonate_landlord_id: number;
        impersonate_session_id: string;
      };
      setAccessToken(d.access_token);
      setImpersonateToken(d.access_token, {
        landlordId: d.impersonate_landlord_id,
        sessionId: d.impersonate_session_id,
      });
      router.push("/dashboard");
    } catch (e: unknown) {
      toast.error(e instanceof Error ? e.message : "Không vào được chế độ hỗ trợ");
    } finally {
      setImpersonatePending(false);
    }
  };

  // ── Query ───────────────────────────────────────────────────────────────────
  const filters = {
    page,
    page_size: 10,
    ...(search.trim() ? { search: search.trim() } : {}),
    ...(roleFilter !== "all" ? { role: Number(roleFilter) } : {}),
  };

  const { data: queryData, isLoading } = useAccounts(filters);
  const { data: landlordProfile } = useLandlordProfile();
  const accounts = queryData?.items ?? [];
  const pagination = queryData?.pagination ?? null;

  // ── Mutations ───────────────────────────────────────────────────────────────
  const createMutation = useCreateAccount();
  const updateMutation = useUpdateAccount();
  const updateStatusMutation = useUpdateAccountStatus();
  const toggleIotMutation = useToggleAccountIot();
  const [pendingIotToggle, setPendingIotToggle] = useState<AccountResponse | null>(null);

  // ── Handlers ────────────────────────────────────────────────────────────────
  const handleOpenCreate = () => {
    setEditingAccount(null);
    setDialogOpen(true);
  };

  const handleOpenEdit = (account: AccountResponse) => {
    setEditingAccount(account);
    setDialogOpen(true);
  };

  const handleToggleStatus = (account: AccountResponse) => {
    if (account.account_id === user?.account_id) {
      toast.error("Không thể tự khóa tài khoản của chính mình");
      return;
    }
    const newStatus = account.status === 1 ? 0 : 1;
    updateStatusMutation.mutate(
      { id: account.account_id, status: newStatus },
      {
        onSuccess: () =>
          toast.success(
            newStatus === 1
              ? "Mở khóa tài khoản thành công"
              : "Khóa tài khoản thành công"
          ),
        onError: (err: Error) =>
          toast.error(err.message ?? "Cập nhật trạng thái thất bại"),
      }
    );
  };

  const handleToggleIot = (account: AccountResponse) => {
    const turningOff = account.iot_enabled === 1;
    if (turningOff) {
      setPendingIotToggle(account);
      return;
    }
    toggleIotMutation.mutate(
      { id: account.account_id, iot_enabled: 1 },
      {
        onSuccess: () => toast.success("Bật IoT thành công"),
        onError: (err: Error) =>
          toast.error(err.message ?? "Cập nhật IoT thất bại"),
      },
    );
  };

  const confirmDisableIot = () => {
    if (!pendingIotToggle) return;
    toggleIotMutation.mutate(
      { id: pendingIotToggle.account_id, iot_enabled: 0 },
      {
        onSuccess: () => {
          toast.success("Đã tắt IoT — thiết bị đã được unassign");
          setPendingIotToggle(null);
        },
        onError: (err: Error) => {
          toast.error(err.message ?? "Cập nhật IoT thất bại");
          setPendingIotToggle(null);
        },
      },
    );
  };

  const [adminTempPassword, setAdminTempPassword] = useState<string | null>(null);

  const handleCreate = async (values: CreateFormValues) => {
    if (isAdmin) {
      if (!values.tax_code?.trim() || !values.house_address?.trim()) {
        toast.error("Mã số thuế và địa chỉ nhà trọ là bắt buộc khi tạo chủ trọ");
        return;
      }
      try {
        const res = await adminApi.createLandlord({
          username: values.username,
          full_name: values.full_name,
          tax_code: values.tax_code.trim(),
          house_address: values.house_address.trim(),
          phone: values.phone?.trim() || undefined,
          email: values.email?.trim() || undefined,
          cccd: values.cccd?.trim() || undefined,
        });
        const data = res.data as unknown as { temp_password: string };
        setAdminTempPassword(data.temp_password);
        setDialogOpen(false);
        toast.success("Tạo chủ trọ thành công");
        qc.invalidateQueries({ queryKey: ["accounts"] });
      } catch (e: unknown) {
        toast.error(e instanceof Error ? e.message : "Tạo chủ trọ thất bại");
      }
      return;
    }

    const payload: Record<string, unknown> = {
      username: values.username,
      password: values.password?.trim() || undefined,
      full_name: values.full_name,
      role: Number(values.role),
    };
    if (values.phone?.trim()) payload.phone = values.phone.trim();
    if (values.email?.trim()) payload.email = values.email.trim();
    if (values.cccd?.trim()) payload.cccd = values.cccd.trim();
    if (values.date_of_birth?.trim()) payload.date_of_birth = values.date_of_birth.trim();
    if (values.gender?.trim()) payload.gender = values.gender.trim();
    if (values.place_of_origin?.trim()) {
      payload.place_of_origin = values.place_of_origin.trim();
    }
    if (values.permanent_address?.trim()) {
      payload.permanent_address = values.permanent_address.trim();
    }
    createMutation.mutate(payload, {
      onSuccess: () => {
        toast.success("Tạo tài khoản thành công");
        setDialogOpen(false);
      },
      onError: (err: Error) =>
        toast.error(err.message ?? "Tạo tài khoản thất bại"),
    });
  };

  const handleEdit = (values: EditFormValues) => {
    if (!editingAccount) return;
    const payload: Record<string, unknown> = {
      full_name: values.full_name,
      role: Number(values.role),
    };
    if (values.phone?.trim()) payload.phone = values.phone.trim();
    if (values.email?.trim()) payload.email = values.email.trim();
    if (values.cccd?.trim()) payload.cccd = values.cccd.trim();
    if (values.date_of_birth?.trim()) payload.date_of_birth = values.date_of_birth.trim();
    if (values.gender?.trim()) payload.gender = values.gender.trim();
    if (values.place_of_origin?.trim()) {
      payload.place_of_origin = values.place_of_origin.trim();
    }
    if (values.permanent_address?.trim()) {
      payload.permanent_address = values.permanent_address.trim();
    }
    updateMutation.mutate(
      { id: editingAccount.account_id, data: payload },
      {
        onSuccess: () => {
          toast.success("Cập nhật tài khoản thành công");
          setDialogOpen(false);
          setEditingAccount(null);
        },
        onError: (err: Error) =>
          toast.error(err.message ?? "Cập nhật tài khoản thất bại"),
      }
    );
  };

  const handleSearchChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setSearch(e.target.value);
    setPage(1);
  };

  const handleRoleFilterChange = (value: string) => {
    setRoleFilter(value);
    setPage(1);
  };

  // ── Columns (memoised) ──────────────────────────────────────────────────────
  const columns = useMemo(
    () =>
      getAccountColumns({
        onEdit: handleOpenEdit,
        onToggleStatus: handleToggleStatus,
        onToggleIot: handleToggleIot,
        isStatusPending: updateStatusMutation.isPending,
        isIotPending: toggleIotMutation.isPending,
        currentUserId: user?.account_id,
        isAdmin,
        onImpersonate: handleImpersonate,
        isImpersonatePending: impersonatePending,
      }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [
      updateStatusMutation.isPending,
      toggleIotMutation.isPending,
      isAdmin,
      impersonatePending,
    ]
  );

  // ── Render ──────────────────────────────────────────────────────────────────
  return (
    <div className="space-y-6 animate-fade-in">
      <PageHeader
        title="Quản lý tài khoản"
        description={
          isAdmin
            ? "Quản lý chủ trọ + tài khoản người dùng trong hệ thống"
            : "Quản lý tài khoản người dùng trong hệ thống"
        }
        action={
          <Button className="rounded-xl h-11 text-[15px] font-semibold btn-press tap-target" onClick={handleOpenCreate}>
            <Plus className="mr-2 h-4 w-4" />
            Thêm tài khoản
          </Button>
        }
      />

      {isAdmin && adminStats && (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <Card>
            <CardHeader>
              <CardTitle className="text-xs uppercase text-muted-foreground">
                Tổng chủ trọ
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{adminStats.total_landlords}</div>
              <div className="text-xs text-muted-foreground">
                Active {adminStats.total_landlords_active} · Locked{" "}
                {adminStats.total_landlords_locked}
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardHeader>
              <CardTitle className="text-xs uppercase text-muted-foreground">
                Tổng phòng
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{adminStats.total_rooms}</div>
              <div className="text-xs text-muted-foreground">
                Đã thuê: {adminStats.total_rooms_occupied}
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      <div className="flex flex-col sm:flex-row gap-3">
        <Input
          placeholder="Tìm kiếm theo tên, email..."
          value={search}
          onChange={handleSearchChange}
          className="rounded-xl h-11 text-[15px] sm:max-w-xs"
        />
        <Select value={roleFilter} onValueChange={handleRoleFilterChange}>
          <SelectTrigger className="rounded-xl h-11 sm:w-[180px]">
            <SelectValue placeholder="Vai trò" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">Tất cả vai trò</SelectItem>
            {ROLE_OPTIONS.map((opt) => (
              <SelectItem key={opt.value} value={opt.value}>
                {opt.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      <DataTable<AccountResponse>
        columns={columns}
        data={accounts}
        loading={isLoading}
        pagination={pagination}
        onPageChange={(p) => setPage(p)}
        keyExtractor={(r) => r.account_id}
        emptyMessage="Không có tài khoản nào"
      />

      <AccountFormDialog
        open={dialogOpen}
        onOpenChange={setDialogOpen}
        editingAccount={editingAccount}
        landlordProfile={landlordProfile}
        onSubmitCreate={handleCreate}
        onSubmitEdit={handleEdit}
        isPending={createMutation.isPending || updateMutation.isPending}
        isAdmin={isAdmin}
      />

      <AlertDialog
        open={adminTempPassword !== null}
        onOpenChange={(open) => !open && setAdminTempPassword(null)}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Tạo chủ trọ thành công</AlertDialogTitle>
            <AlertDialogDescription>
              Mật khẩu tạm thời (chỉ hiển thị MỘT lần — sao lưu ngay):
            </AlertDialogDescription>
          </AlertDialogHeader>
          <div className="rounded bg-amber-100 p-3 font-mono text-lg text-amber-900">
            {adminTempPassword}
          </div>
          <p className="text-xs text-muted-foreground">
            Chủ trọ sẽ phải đổi mật khẩu khi đăng nhập lần đầu.
          </p>
          <AlertDialogFooter>
            <AlertDialogAction onClick={() => setAdminTempPassword(null)}>
              Đã sao lưu
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>

      <AlertDialog
        open={pendingIotToggle !== null}
        onOpenChange={(open) => !open && setPendingIotToggle(null)}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Tắt IoT cho chủ trọ?</AlertDialogTitle>
            <AlertDialogDescription>
              Hành động này sẽ snapshot chỉ số điện/nước cuối kỳ cho tất cả
              thiết bị đang gán, rồi hủy gán toàn bộ thiết bị. Bạn chắc chứ?
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Hủy</AlertDialogCancel>
            <AlertDialogAction
              onClick={confirmDisableIot}
              disabled={toggleIotMutation.isPending}
            >
              Tắt IoT
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
