"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Wifi, WifiOff, Zap, Droplets, Activity } from "lucide-react";
import type { IotDeviceDetail } from "../types";

interface Props {
  detail: IotDeviceDetail;
}

export function DeviceDetailPanel({ detail }: Props) {
  const sensor = detail.sensor as Record<string, unknown> | null;
  const connection = detail.connection as Record<string, unknown> | null;
  const cumulative = detail.cumulative as Record<string, unknown> | null;
  const isOnline = sensor?.is_online === true;

  return (
    <div className="space-y-4">
      <Card>
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <CardTitle className="text-base">{detail.device_id}</CardTitle>
            <Badge
              className={
                isOnline
                  ? "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/50 dark:text-emerald-300 border-0 gap-1.5"
                  : "bg-red-100 text-red-800 dark:bg-red-900/50 dark:text-red-300 border-0 gap-1.5"
              }
            >
              {isOnline ? <Wifi className="h-3.5 w-3.5" /> : <WifiOff className="h-3.5 w-3.5" />}
              {isOnline ? "Trực tuyến" : "Ngoại tuyến"}
            </Badge>
          </div>
        </CardHeader>
        <CardContent className="space-y-2 text-sm">
          {detail.room_number && <p>Phòng: <strong>{detail.room_number}</strong></p>}
          {detail.label && <p>Nhãn: {detail.label}</p>}
          {connection && <p>IP: {String(connection.ip_address ?? "Không có")}</p>}
          {sensor && <p>Trạng thái cảm biến: {String(sensor.status ?? "Không xác định")}</p>}
        </CardContent>
      </Card>

      {cumulative && (
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base flex items-center gap-2">
              <Activity className="h-4 w-4" /> Tích lũy
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 gap-4">
              <div className="flex items-center gap-3">
                <div className="p-2 rounded-lg bg-amber-50 dark:bg-amber-900/20">
                  <Zap className="h-5 w-5 text-amber-500" />
                </div>
                <div>
                  <p className="text-xs text-muted-foreground">Tổng điện</p>
                  <p className="text-lg font-bold">{Number(cumulative.cumulative_electricity ?? 0).toFixed(2)}</p>
                  <p className="text-xs text-muted-foreground">kWh</p>
                </div>
              </div>
              <div className="flex items-center gap-3">
                <div className="p-2 rounded-lg bg-blue-50 dark:bg-blue-900/20">
                  <Droplets className="h-5 w-5 text-blue-500" />
                </div>
                <div>
                  <p className="text-xs text-muted-foreground">Tổng nước</p>
                  <p className="text-lg font-bold">{Number(cumulative.cumulative_water ?? 0).toFixed(2)}</p>
                  <p className="text-xs text-muted-foreground">L</p>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {detail.alerts && detail.alerts.length > 0 && (
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base text-red-600">Cảnh báo</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2 text-sm">
              {(detail.alerts as Array<Record<string, unknown>>).slice(0, 5).map((alert, index) => (
                <div
                  key={index}
                  className="flex justify-between items-center p-2 rounded bg-red-50 dark:bg-red-900/10"
                >
                  <span>{String(alert.message ?? alert.type ?? "Cảnh báo")}</span>
                  <span className="text-xs text-muted-foreground">{String(alert.time ?? "")}</span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
