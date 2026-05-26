"use client";

import { useState } from "react";
import Link from "next/link";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Wifi, WifiOff, ExternalLink, Unlink, Power, PowerOff, UploadCloud } from "lucide-react";
import { toast } from "sonner";
import { useUnassignDevice, useToggleIotService } from "../hooks";
import type { IotDevice } from "../types";
import { useAuth } from "@/lib/auth";
import { DeviceOtaDialog } from "./DeviceOtaDialog";

interface Props {
  devices: IotDevice[];
}

export function DeviceListTable({ devices }: Props) {
  const unassign = useUnassignDevice();
  const toggleService = useToggleIotService();
  const { isAdmin } = useAuth();
  const admin = isAdmin();
  const [otaDeviceId, setOtaDeviceId] = useState<string | null>(null);

  const handleUnassign = async (deviceId: string) => {
    try {
      await unassign.mutateAsync(deviceId);
      toast.success("Hủy gán thiết bị thành công");
    } catch (error) {
      toast.error(
        error instanceof Error ? error.message : "Không thể hủy gán thiết bị"
      );
    }
  };

  const handleToggleService = async (deviceId: string, enabled: boolean) => {
    try {
      await toggleService.mutateAsync({ deviceId, enabled });
      toast.success(enabled ? "Đã bật dịch vụ IoT" : "Đã tắt dịch vụ IoT");
    } catch (error) {
      toast.error(
        error instanceof Error ? error.message : "Không thể đổi trạng thái dịch vụ"
      );
    }
  };

  if (devices.length === 0) {
    return (
      <Card>
        <CardContent className="py-10 text-center text-muted-foreground">
          Chưa có thiết bị IoT nào kết nối.
        </CardContent>
      </Card>
    );
  }

  return (
    <>
      <Card>
        <CardContent className="p-0">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b bg-muted/40">
                  <th className="text-left p-3 font-medium">Thiết bị</th>
                  <th className="text-left p-3 font-medium">Kết nối</th>
                  <th className="text-left p-3 font-medium">Chủ trọ</th>
                  <th className="text-left p-3 font-medium">Phòng</th>
                  <th className="text-left p-3 font-medium">Dịch vụ</th>
                  <th className="text-left p-3 font-medium">Nhãn</th>
                  <th className="text-left p-3 font-medium">Cập nhật</th>
                  <th className="text-right p-3 font-medium">Thao tác</th>
                </tr>
              </thead>
              <tbody>
                {devices.map((device) => {
                  const assigned = !!device.room_id;
                  const serviceOn = !!device.service_enabled;
                  return (
                    <tr key={device.device_id} className="border-b last:border-0 hover:bg-muted/20">
                      <td className="p-3 font-medium">{device.device_id}</td>
                      <td className="p-3">
                        <Badge
                          className={
                            device.is_online
                              ? "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/50 dark:text-emerald-300 border-0 gap-1"
                              : "bg-gray-100 text-gray-600 dark:bg-gray-800/50 dark:text-gray-400 border-0 gap-1"
                          }
                        >
                          {device.is_online ? <Wifi className="h-3 w-3" /> : <WifiOff className="h-3 w-3" />}
                          {device.is_online ? "Trực tuyến" : "Ngoại tuyến"}
                        </Badge>
                      </td>
                      <td className="p-3">
                        {device.landlord_full_name ? (
                          <div className="leading-tight">
                            <div className="font-medium">{device.landlord_full_name}</div>
                            <div className="text-xs text-muted-foreground">@{device.landlord_username}</div>
                          </div>
                        ) : (
                          <span className="text-muted-foreground">—</span>
                        )}
                      </td>
                      <td className="p-3">
                        {device.room_number ?? <span className="text-muted-foreground">Chưa gán</span>}
                      </td>
                      <td className="p-3">
                        {assigned ? (
                          <Badge
                            className={
                              serviceOn
                                ? "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/50 dark:text-emerald-300 border-0 gap-1"
                                : "bg-amber-100 text-amber-800 dark:bg-amber-900/50 dark:text-amber-300 border-0 gap-1"
                            }
                          >
                            {serviceOn ? <Power className="h-3 w-3" /> : <PowerOff className="h-3 w-3" />}
                            {serviceOn ? "Đang bật" : "Đã tắt"}
                          </Badge>
                        ) : (
                          <span className="text-muted-foreground text-xs">—</span>
                        )}
                      </td>
                      <td className="p-3">{device.label ?? "-"}</td>
                      <td className="p-3 text-muted-foreground text-xs">{device.last_update ?? "-"}</td>
                      <td className="p-3 text-right space-x-1 whitespace-nowrap">
                        <Link href={`/iot/${device.device_id}`}>
                          <Button variant="ghost" size="icon" className="h-8 w-8" title="Chi tiết">
                            <ExternalLink className="h-4 w-4" />
                          </Button>
                        </Link>
                        {admin && assigned && (
                          <Button
                            variant="ghost"
                            size="icon"
                            className={
                              serviceOn
                                ? "h-8 w-8 text-amber-600 hover:text-amber-700"
                                : "h-8 w-8 text-emerald-600 hover:text-emerald-700"
                            }
                            onClick={() => handleToggleService(device.device_id, !serviceOn)}
                            disabled={toggleService.isPending}
                            title={serviceOn ? "Tắt dịch vụ IoT" : "Bật dịch vụ IoT"}
                          >
                            {serviceOn ? <PowerOff className="h-4 w-4" /> : <Power className="h-4 w-4" />}
                          </Button>
                        )}
                        {admin && (
                          <Button
                            variant="ghost"
                            size="icon"
                            className="h-8 w-8 text-blue-600 hover:text-blue-700"
                            onClick={() => setOtaDeviceId(device.device_id)}
                            title="OTA firmware"
                          >
                            <UploadCloud className="h-4 w-4" />
                          </Button>
                        )}
                        {admin && assigned && (
                          <Button
                            variant="ghost"
                            size="icon"
                            className="h-8 w-8 text-red-500 hover:text-red-700"
                            onClick={() => handleUnassign(device.device_id)}
                            disabled={unassign.isPending}
                            title="Hủy gán phòng"
                          >
                            <Unlink className="h-4 w-4" />
                          </Button>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>

      {otaDeviceId && (
        <DeviceOtaDialog
          deviceId={otaDeviceId}
          open={!!otaDeviceId}
          onOpenChange={(open) => !open && setOtaDeviceId(null)}
        />
      )}
    </>
  );
}
