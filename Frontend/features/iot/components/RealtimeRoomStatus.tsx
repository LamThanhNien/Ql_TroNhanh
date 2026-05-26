"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Zap, Droplet, Activity, AlertTriangle, WifiOff } from "lucide-react";
import { useEffect } from "react";
import { useIotCumulative, useIotMappings, useIotAutoFill } from "../hooks";
import type { IotCumulative, IotMapping } from "../types";

const OFFLINE_THRESHOLD_MS = 5 * 60 * 1000;

function formatLastSeen(iso: string | null): string {
  if (!iso) return "Chưa có dữ liệu";
  const date = new Date(iso);
  const diff = Date.now() - date.getTime();
  if (diff < 60_000) return "Vừa xong";
  if (diff < 3_600_000) return `${Math.floor(diff / 60_000)} phút trước`;
  if (diff < 86_400_000) return `${Math.floor(diff / 3_600_000)} giờ trước`;
  return date.toLocaleString("vi-VN");
}

function deviceState(cum: IotCumulative | undefined): {
  label: string;
  variant: "default" | "secondary" | "destructive" | "outline";
  icon: typeof Activity;
} {
  if (!cum || !cum.last_update) {
    return { label: "Chưa kết nối", variant: "outline", icon: WifiOff };
  }
  const ts = new Date(cum.last_update).getTime();
  if (!Number.isFinite(ts)) {
    return { label: "Chưa kết nối", variant: "outline", icon: WifiOff };
  }
  const age = Date.now() - ts;
  if (age > OFFLINE_THRESHOLD_MS || cum.is_online === false) {
    return { label: "Offline", variant: "destructive", icon: WifiOff };
  }
  if (age > OFFLINE_THRESHOLD_MS / 2) {
    return { label: "Tín hiệu yếu", variant: "secondary", icon: AlertTriangle };
  }
  return { label: "Hoạt động", variant: "default", icon: Activity };
}

export function RealtimeRoomStatus() {
  const {
    data: mappings,
    isLoading: mappingsLoading,
    error: mappingsError,
  } = useIotMappings();
  const { data: cumulative, isLoading: cumLoading } = useIotCumulative({
    refetchInterval: 60_000,
  });

  const autoFill = useIotAutoFill();
  useEffect(() => {
    const now = new Date();
    const run = () => {
      autoFill.mutate({ month: now.getMonth() + 1, year: now.getFullYear() });
    };
    run();
    const id = window.setInterval(run, 60_000);
    return () => window.clearInterval(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  if (mappingsError) {
    return (
      <Card>
        <CardContent className="py-6 text-sm text-destructive">
          Không tải được danh sách thiết bị:{" "}
          {mappingsError instanceof Error ? mappingsError.message : "lỗi không xác định"}
        </CardContent>
      </Card>
    );
  }

  if (mappingsLoading || cumLoading) {
    return (
      <Card>
        <CardContent className="py-6 text-sm text-muted-foreground">
          Đang tải trạng thái thiết bị...
        </CardContent>
      </Card>
    );
  }

  const activeMappingsRaw = (mappings ?? []).filter((m: IotMapping) => m.is_active);
  const seenDevice = new Set<string>();
  const activeMappings: IotMapping[] = [];
  for (const m of [...activeMappingsRaw].sort((a, b) => (b.id ?? 0) - (a.id ?? 0))) {
    if (seenDevice.has(m.device_id)) continue;
    seenDevice.add(m.device_id);
    activeMappings.push(m);
  }
  if (activeMappings.length === 0) {
    return (
      <Card>
        <CardContent className="py-6 text-sm text-muted-foreground">
          Chưa có thiết bị IoT nào được gán vào phòng.
        </CardContent>
      </Card>
    );
  }

  const cumByDevice = new Map<string, IotCumulative>();
  for (const c of cumulative ?? []) cumByDevice.set(c.device_id, c);

  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="text-base flex items-center gap-2">
          <Activity className="h-4 w-4 text-emerald-500" />
          Điện nước realtime
          <span className="text-xs font-normal text-muted-foreground ml-auto">
            Cập nhật mỗi 1 phút
          </span>
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {activeMappings.map((m) => {
            const cum = cumByDevice.get(m.device_id);
            const state = deviceState(cum);
            const StateIcon = state.icon;
            return (
              <div
                key={m.id}
                className="rounded-xl border bg-card p-4 space-y-3 transition-colors hover:border-primary/40"
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <div className="font-semibold text-[15px] truncate">
                      Phòng {m.room_number ?? m.room_id}
                    </div>
                    <div className="text-xs text-muted-foreground truncate">
                      {m.device_id}
                      {m.label ? ` • ${m.label}` : ""}
                    </div>
                  </div>
                  <Badge variant={state.variant} className="gap-1 shrink-0">
                    <StateIcon className="h-3 w-3" />
                    {state.label}
                  </Badge>
                </div>

                <div className="grid grid-cols-2 gap-2">
                  <div className="rounded-lg bg-amber-500/10 p-2">
                    <div className="flex items-center gap-1 text-xs text-amber-700 dark:text-amber-400">
                      <Zap className="h-3 w-3" />
                      Điện
                    </div>
                    <div className="font-semibold tabular-nums">
                      {cum ? cum.cumulative_electricity.toFixed(2) : "—"}{" "}
                      <span className="text-xs font-normal text-muted-foreground">
                        kWh
                      </span>
                    </div>
                  </div>
                  <div className="rounded-lg bg-sky-500/10 p-2">
                    <div className="flex items-center gap-1 text-xs text-sky-700 dark:text-sky-400">
                      <Droplet className="h-3 w-3" />
                      Nước
                    </div>
                    <div className="font-semibold tabular-nums">
                      {cum ? cum.cumulative_water.toFixed(2) : "—"}{" "}
                      <span className="text-xs font-normal text-muted-foreground">
                        m³
                      </span>
                    </div>
                  </div>
                </div>

                <div className="text-xs text-muted-foreground">
                  {formatLastSeen(cum?.last_update ?? null)}
                </div>
              </div>
            );
          })}
        </div>
      </CardContent>
    </Card>
  );
}
