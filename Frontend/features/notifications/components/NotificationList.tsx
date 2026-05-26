"use client";

import { BellOff } from "lucide-react";

import type { NotificationResponse } from "@/features/notifications/types";
import { formatDateTime } from "@/lib/utils";

import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";

interface NotificationListProps {
  notifications: NotificationResponse[];
  loading: boolean;
  onNotificationClick: (notification: NotificationResponse) => void;
}

export function NotificationList({
  notifications,
  loading,
  onNotificationClick,
}: NotificationListProps) {
  if (loading) {
    return (
      <div className="space-y-2">
        {Array.from({ length: 6 }).map((_, i) => (
          <div key={i} className="rounded-lg border p-4 space-y-2">
            <Skeleton className="h-4 w-1/3" />
            <Skeleton className="h-3 w-2/3" />
            <Skeleton className="h-3 w-1/4" />
          </div>
        ))}
      </div>
    );
  }

  if (notifications.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-16 text-muted-foreground gap-3">
        <BellOff className="h-10 w-10" />
        <p>Không có thông báo nào</p>
      </div>
    );
  }

  return (
    <div className="space-y-2">
      {notifications.map((notification) => (
        <button
          key={notification.notification_id}
          className={`w-full text-left rounded-lg border p-4 transition-colors hover:bg-muted/50 focus:outline-none focus-visible:ring-2 focus-visible:ring-ring ${
            !notification.is_read
              ? "bg-blue-50 border-blue-200 dark:bg-blue-950/20 dark:border-blue-800"
              : "bg-card"
          }`}
          onClick={() => onNotificationClick(notification)}
        >
          <div className="flex items-start justify-between gap-3">
            <div className="flex items-start gap-3 min-w-0 flex-1">
              {!notification.is_read && (
                <span className="mt-1.5 h-2 w-2 rounded-full bg-blue-500 shrink-0" />
              )}
              {notification.is_read && (
                <span className="mt-1.5 h-2 w-2 rounded-full bg-transparent shrink-0" />
              )}

              <div className="min-w-0 flex-1">
                <p
                  className={`text-sm leading-snug ${
                    !notification.is_read ? "font-semibold" : "font-medium"
                  }`}
                >
                  {notification.title}
                </p>
                <p className="mt-1 text-sm text-muted-foreground line-clamp-2">
                  {notification.content}
                </p>
              </div>
            </div>

            <div className="flex flex-col items-end gap-1 shrink-0">
              <span className="text-xs text-muted-foreground whitespace-nowrap">
                {formatDateTime(notification.created_date)}
              </span>
              {!notification.is_read && (
                <Badge className="text-[10px] px-1.5 py-0 bg-blue-500 hover:bg-blue-500">
                  Mới
                </Badge>
              )}
            </div>
          </div>
        </button>
      ))}
    </div>
  );
}
