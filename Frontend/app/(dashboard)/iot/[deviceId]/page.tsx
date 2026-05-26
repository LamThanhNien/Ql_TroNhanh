"use client";

import { use } from "react";
import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useIotDevice } from "@/features/iot/hooks";
import { DeviceDetailPanel } from "@/features/iot/components/DeviceDetailPanel";
import { DeviceHistoryChart } from "@/features/iot/components/DeviceHistoryChart";

interface Props {
  params: Promise<{ deviceId: string }>;
}

export default function IotDeviceDetailPage({ params }: Props) {
  const { deviceId } = use(params);
  const { data: detail, isLoading, isError, error } = useIotDevice(deviceId);

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center gap-3">
        <Link href="/iot">
          <Button variant="ghost" size="icon" className="h-9 w-9">
            <ArrowLeft className="h-5 w-5" />
          </Button>
        </Link>
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Chi tiết thiết bị</h1>
          <p className="text-muted-foreground text-sm">{deviceId}</p>
        </div>
      </div>

      {isLoading ? (
        <div className="text-muted-foreground">Đang tải...</div>
      ) : isError || !detail ? (
        <div className="text-red-500">
          {error instanceof Error ? error.message : "Không tìm thấy thiết bị hoặc không thể kết nối dịch vụ IoT."}
        </div>
      ) : (
        <div className="grid gap-6 lg:grid-cols-[1fr_1.5fr]">
          <DeviceDetailPanel detail={detail} />
          <DeviceHistoryChart deviceId={deviceId} />
        </div>
      )}
    </div>
  );
}
