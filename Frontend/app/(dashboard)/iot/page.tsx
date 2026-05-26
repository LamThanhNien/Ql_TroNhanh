"use client";

import { PageHeader } from "@/components/shared/PageHeader";
import { useIotDevices, useIotAssignmentStatus } from "@/features/iot/hooks";
import { useRooms } from "@/features/rooms/hooks";
import type { RoomResponse } from "@/features/rooms/types";
import { DeviceListTable } from "@/features/iot/components/DeviceListTable";
import { DeviceAssignDialog } from "@/features/iot/components/DeviceAssignDialog";
import { IotHealthBadge } from "@/features/iot/components/IotHealthBadge";
import { useAuth } from "@/lib/auth";

export default function IotPage() {
  const { isAdmin } = useAuth();
  const { data: devices, isLoading, isError, error } = useIotDevices();
  const { data: roomsData } = useRooms({ page_size: 500 });
  const { data: assignmentStatus } = useIotAssignmentStatus();
  const rooms: RoomResponse[] = roomsData?.items ?? [];

  return (
    <div className="space-y-6 animate-fade-in">
      <PageHeader
        title="Thiết bị IoT"
        description={isAdmin()
          ? "Quản lý thiết bị IoT đo điện, nước tự động"
          : "Theo dõi thiết bị IoT (chỉ admin có quyền gán/hủy gán)"}
        action={
          <div className="flex items-center gap-2">
            <IotHealthBadge />
            {isAdmin() && devices && (
              <DeviceAssignDialog
                devices={devices}
                rooms={rooms}
                assignmentEnabled={assignmentStatus?.enabled ?? false}
                disabledReason={assignmentStatus?.reason ?? null}
              />
            )}
          </div>
        }
      />

      {isLoading ? (
        <div className="text-muted-foreground">Đang tải...</div>
      ) : isError ? (
        <div className="text-muted-foreground">
          {error instanceof Error ? error.message : "Không thể tải danh sách thiết bị IoT"}
        </div>
      ) : (
        <DeviceListTable devices={devices ?? []} />
      )}
    </div>
  );
}
