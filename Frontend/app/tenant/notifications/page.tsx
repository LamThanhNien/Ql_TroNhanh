"use client";

import { useState } from "react";
import { toast } from "sonner";
import { CheckCheck } from "lucide-react";

import type { NotificationResponse } from "@/features/notifications/types";
import {
  useNotifications,
  useUnreadCount,
  useMarkRead,
  useMarkAllRead,
} from "@/features/notifications/hooks";
import { NotificationList } from "@/features/notifications/components/NotificationList";

import { PageHeader } from "@/components/shared/PageHeader";

import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";

const READ_FILTER_OPTIONS = [
  { value: "all", label: "Tất cả" },
  { value: "false", label: "Chưa đọc" },
  { value: "true", label: "Đã đọc" },
] as const;

export default function TenantNotificationsPage() {
  const [page, setPage] = useState(1);
  const [readFilter, setReadFilter] = useState<string>("all");

  const filters = {
    page,
    page_size: 20,
    ...(readFilter !== "all" ? { is_read: readFilter === "true" } : {}),
  };

  const { data: queryData, isLoading } = useNotifications(filters);
  const notifications: NotificationResponse[] = queryData?.items ?? [];
  const pagination = queryData?.pagination ?? null;

  const { data: unreadCount = 0 } = useUnreadCount();

  const markReadMutation = useMarkRead();
  const markAllReadMutation = useMarkAllRead();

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

  return (
    <div className="space-y-6 animate-fade-in">
      <PageHeader
        title="Thông báo"
        description={
          unreadCount > 0
            ? `Bạn có ${unreadCount} thông báo chưa đọc`
            : "Thông báo từ chủ trọ và hệ thống"
        }
      />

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

      <NotificationList
        notifications={notifications}
        loading={isLoading}
        onNotificationClick={handleNotificationClick}
      />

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
    </div>
  );
}
