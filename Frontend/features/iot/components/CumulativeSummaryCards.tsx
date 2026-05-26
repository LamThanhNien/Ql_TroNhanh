"use client";

import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Zap, Droplets, Wifi, WifiOff } from "lucide-react";
import { useIotCumulative } from "../hooks";

export function CumulativeSummaryCards() {
  const { data: cumulatives, isLoading, isError, error } = useIotCumulative();

  if (isLoading) {
    return <div className="text-muted-foreground">Đang tải...</div>;
  }

  if (isError) {
    return (
      <div className="text-muted-foreground">
        {error instanceof Error ? error.message : "Không thể tải dữ liệu tích lũy"}
      </div>
    );
  }

  if (!cumulatives || cumulatives.length === 0) {
    return <div className="text-muted-foreground">Chưa có thiết bị nào.</div>;
  }

  return (
    <div className="grid gap-4 grid-cols-1 sm:grid-cols-2 lg:grid-cols-3">
      {cumulatives.map((cumulative) => (
        <Card key={cumulative.device_id}>
          <CardContent className="pt-5 space-y-3">
            <div className="flex items-center justify-between">
              <span className="font-semibold text-sm">{cumulative.device_id}</span>
              <Badge
                className={
                  cumulative.is_online
                    ? "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/50 dark:text-emerald-300 border-0 gap-1"
                    : "bg-gray-100 text-gray-600 dark:bg-gray-800/50 dark:text-gray-400 border-0 gap-1"
                }
              >
                {cumulative.is_online ? <Wifi className="h-3 w-3" /> : <WifiOff className="h-3 w-3" />}
                {cumulative.is_online ? "Trực tuyến" : "Ngoại tuyến"}
              </Badge>
            </div>
            {cumulative.room_number && (
              <p className="text-xs text-muted-foreground">Phòng: {cumulative.room_number}</p>
            )}
            <div className="grid grid-cols-2 gap-3 text-sm">
              <div className="flex items-center gap-2">
                <Zap className="h-4 w-4 text-amber-500" />
                <div>
                  <p className="text-muted-foreground text-xs">Điện</p>
                  <p className="font-medium">{cumulative.cumulative_electricity.toFixed(2)} kWh</p>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <Droplets className="h-4 w-4 text-blue-500" />
                <div>
                  <p className="text-muted-foreground text-xs">Nước</p>
                  <p className="font-medium">{cumulative.cumulative_water.toFixed(2)} L</p>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
