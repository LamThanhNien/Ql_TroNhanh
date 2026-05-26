"use client";

import { useState } from "react";
import { toast } from "sonner";
import { Plus, Megaphone, CheckCheck } from "lucide-react";

import type { NotificationResponse } from "@/features/notifications/types";
import type { CustomerResponse } from "@/features/customers/types";
import type { ContractResponse } from "@/features/contracts/types";
import {
  useNotifications,
  useUnreadCount,
  useCreateNotification,
  useBroadcastNotification,
  useMarkRead,
  useMarkAllRead,
} from "@/features/notifications/hooks";
import { useCustomers } from "@/features/customers/hooks";
import { useContracts } from "@/features/contracts/hooks";
import {
  NotificationFormDialog,
  type NotifRecipient,
} from "@/features/notifications/components/NotificationFormDialog";
import type { SendFormValues } from "@/features/notifications/components/NotificationFormDialog";
import { BroadcastDialog } from "@/features/notifications/components/BroadcastDialog";
import type { BroadcastFormValues } from "@/features/notifications/components/BroadcastDialog";
import { NotificationList } from "@/features/notifications/components/NotificationList";

import { PageHeader } from "@/components/shared/PageHeader";
import { useAuth } from "@/lib/auth";

import { useMemo } from "react";

import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";

// ─── Filter options ────────────────────────────────────────────────────────────

const READ_FILTER_OPTIONS = [
  { value: "all", label: "Tất cả" },
  { value: "false", label: "Chưa đọc" },
  { value: "true", label: "Đã đọc" },
] as const;

// ─── Main component ───────────────────────────────────────────────────────────

export default function NotificationsPage() {
  const [page, setPage] = useState(1);
  const [readFilter, setReadFilter] = useState<string>("all");

  const [sendDialogOpen, setSendDialogOpen] = useState(false);
  const [broadcastDialogOpen, setBroadcastDialogOpen] = useState(false);

  // ── Queries ──────────────────────────────────────────────────────────────────

  const { user } = useAuth();
  const filters = {
    page,
    page_size: 20,
    ...(user?.role !== 2 ? { include_sent: true } : {}),
    ...(readFilter !== "all" ? { is_read: readFilter === "true" } : {}),
  };

  const { data: queryData, isLoading } = useNotifications(filters);
  const notifications: NotificationResponse[] = queryData?.items ?? [];
  const pagination = queryData?.pagination ?? null;

  const { data: unreadCount = 0 } = useUnreadCount();

  // Recipient picker — load customers + active contracts only when send dialog open.
  const isLandlordOrAdmin = user?.role === 0 || user?.role === 1;
  const recipientsEnabled = isLandlordOrAdmin && sendDialogOpen;
  const { data: customersData, isLoading: customersLoading } = useCustomers(
    isLandlordOrAdmin ? { page_size: 500 } : undefined,
    { enabled: recipientsEnabled },
  );
  const { data: contractsData } = useContracts(
    isLandlordOrAdmin ? { page_size: 500 } : undefined,
    { enabled: recipientsEnabled },
  );

  const recipients: NotifRecipient[] = useMemo(() => {
    if (!isLandlordOrAdmin) return [];
    const customers =
      ((customersData?.items as CustomerResponse[] | undefined) ?? []);
    const contracts =
      ((contractsData?.items as ContractResponse[] | undefined) ?? []);

    // customer_id → most-current room number (active contract)
    const roomByCustomer = new Map<number, string>();
    for (const c of contracts) {
      if (c.status !== 1 && c.status !== 2) continue;
      if (!c.room_number) continue;
      if (!roomByCustomer.has(c.customer_id)) {
        roomByCustomer.set(c.customer_id, c.room_number);
      }
    }

    return customers
      .filter((c) => c.account_id != null)
      .map((c) => ({
        account_id: c.account_id as number,
        full_name: c.full_name,
        phone: c.phone ?? null,
        room_number: roomByCustomer.get(c.customer_id) ?? null,
      }));
  }, [customersData, contractsData, isLandlordOrAdmin]);

  // ── Mutations ────────────────────────────────────────────────────────────────

  const createMutation = useCreateNotification();
  const broadcastMutation = useBroadcastNotification();
  const markReadMutation = useMarkRead();
  const markAllReadMutation = useMarkAllRead();

  // ── Handlers ─────────────────────────────────────────────────────────────────

  const handleNotificationClick = (n: NotificationResponse) => {
    if (!n.is_read) {
      markReadMutation.mutate(n.notification_id, {
        onError: (err: Error) => {
          toast.error(err.message ?? "Không thể đánh dấu đã đọc");
        },
      });
    }
  };

  const handleReadFilterChange = (value: string) => {
    setReadFilter(value);
    setPage(1);
  };

  const handleSendSubmit = (values: SendFormValues) => {
    createMutation.mutate(
      {
        receiver_id: Number(values.receiver_id),
        title: values.title,
        content: values.content,
      },
      {
        onSuccess: () => {
          toast.success("Gửi thông báo thành công");
          setSendDialogOpen(false);
        },
        onError: (err: Error) => {
          toast.error(err.message ?? "Gửi thông báo thất bại");
        },
      }
    );
  };

  const handleBroadcastSubmit = (values: BroadcastFormValues) => {
    broadcastMutation.mutate(
      {
        title: values.title,
        content: values.content,
        target: values.target,
      },
      {
        onSuccess: () => {
          toast.success("Gửi thông báo hàng loạt thành công");
          setBroadcastDialogOpen(false);
        },
        onError: (err: Error) => {
          toast.error(err.message ?? "Gửi thông báo thất bại");
        },
      }
    );
  };

  const handleMarkAllRead = () => {
    markAllReadMutation.mutate(undefined, {
      onSuccess: () => {
        toast.success("Đã đánh dấu tất cả là đã đọc");
      },
      onError: (err: Error) => {
        toast.error(err.message ?? "Thao tác thất bại");
      },
    });
  };

  // ── Render ───────────────────────────────────────────────────────────────────

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Page header */}
      <PageHeader
        title="Thông báo"
        description={
          unreadCount > 0
            ? `Bạn có ${unreadCount} thông báo chưa đọc`
            : "Quản lý thông báo hệ thống"
        }
        action={
          isLandlordOrAdmin ? (
            <div className="flex gap-2">
              <Button variant="outline" className="rounded-xl h-11 text-[15px] font-semibold btn-press tap-target" onClick={() => setSendDialogOpen(true)}>
                <Plus className="mr-2 h-4 w-4" />
                Gửi thông báo
              </Button>
              <Button className="rounded-xl h-11 text-[15px] font-semibold btn-press tap-target" onClick={() => setBroadcastDialogOpen(true)}>
                <Megaphone className="mr-2 h-4 w-4" />
                Gửi hàng loạt
              </Button>
            </div>
          ) : null
        }
      />

      {/* Filter bar */}
      <div className="flex flex-col sm:flex-row gap-3 sm:items-center sm:justify-between">
        <div className="flex gap-2 items-center">
          <Select value={readFilter} onValueChange={handleReadFilterChange}>
            <SelectTrigger className="rounded-xl h-11 w-[160px]">
              <SelectValue placeholder="Lọc theo trạng thái" />
            </SelectTrigger>
            <SelectContent>
              {READ_FILTER_OPTIONS.map((opt) => (
                <SelectItem key={opt.value} value={opt.value}>
                  {opt.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          {unreadCount > 0 && (
            <Badge variant="destructive" className="text-xs">
              {unreadCount} chưa đọc
            </Badge>
          )}
        </div>

        {unreadCount > 0 && (
          <Button
            variant="outline"
            size="sm"
            onClick={handleMarkAllRead}
            disabled={markAllReadMutation.isPending}
            className="rounded-xl h-11 text-[15px] font-semibold btn-press tap-target"
          >
            <CheckCheck className="mr-2 h-4 w-4" />
            {markAllReadMutation.isPending ? "Đang xử lý..." : "Đánh dấu tất cả đã đọc"}
          </Button>
        )}
      </div>

      {/* Notification list */}
      <NotificationList
        notifications={notifications}
        loading={isLoading}
        onNotificationClick={handleNotificationClick}
      />

      {/* Pagination */}
      {pagination && pagination.total_pages > 1 && (
        <div className="flex items-center justify-between text-sm text-muted-foreground">
          <span>
            Trang {pagination.page}/{pagination.total_pages} —{" "}
            {pagination.total_items} thông báo
          </span>
          <div className="flex gap-2">
            <Button
              variant="outline"
              size="sm"
              disabled={pagination.page <= 1}
              onClick={() => setPage((p) => p - 1)}
              className="rounded-xl h-11 text-[15px] font-semibold btn-press tap-target"
            >
              Trước
            </Button>
            <Button
              variant="outline"
              size="sm"
              disabled={pagination.page >= pagination.total_pages}
              onClick={() => setPage((p) => p + 1)}
              className="rounded-xl h-11 text-[15px] font-semibold btn-press tap-target"
            >
              Sau
            </Button>
          </div>
        </div>
      )}

      {isLandlordOrAdmin && (
        <>
          {/* Send individual notification dialog */}
          <NotificationFormDialog
            open={sendDialogOpen}
            onOpenChange={setSendDialogOpen}
            onSubmit={handleSendSubmit}
            isPending={createMutation.isPending}
            recipients={recipients}
            recipientsLoading={customersLoading}
          />

          {/* Broadcast dialog */}
          <BroadcastDialog
            open={broadcastDialogOpen}
            onOpenChange={setBroadcastDialogOpen}
            onSubmit={handleBroadcastSubmit}
            isPending={broadcastMutation.isPending}
          />
        </>
      )}
    </div>
  );
}
