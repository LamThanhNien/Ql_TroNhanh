"use client";

import { useState } from "react";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import { Loader2, RefreshCw, RotateCcw, ShieldAlert, UploadCloud } from "lucide-react";
import { toast } from "sonner";
import {
  useOtaDeploy,
  useOtaRollback,
  useOtaResetStatus,
  useOtaDeployments,
} from "../hooks";
import type { OtaDeployment, OtaRelease } from "../types";

interface Props {
  deviceId: string;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

function getStateVariant(state?: string) {
  if (!state) return "bg-gray-100 text-gray-700";
  if (state === "OTA_SUCCESS") return "bg-emerald-100 text-emerald-800";
  if (state === "OTA_FAIL") return "bg-red-100 text-red-800";
  if (state === "OTA_IN_PROGRESS" || state === "NOTIFYING" || state === "RELEASING") {
    return "bg-blue-100 text-blue-800";
  }
  if (state === "TRAINING" || state === "BUILDING") return "bg-amber-100 text-amber-800";
  if (state === "ROLLING_BACK") return "bg-purple-100 text-purple-800";
  return "bg-gray-100 text-gray-700";
}

export function DeviceOtaDialog({ deviceId, open, onOpenChange }: Props) {
  const { data, isLoading, refetch } = useOtaDeployments(deviceId, open);
  const deploy = useOtaDeploy();
  const rollback = useOtaRollback();
  const reset = useOtaResetStatus();
  const [confirmAction, setConfirmAction] = useState<null | "deploy" | "rollback" | "reset">(null);

  const latest = data?.latest_deployment as OtaDeployment | null | undefined;
  const releases = (data?.releases ?? []) as OtaRelease[];
  const deviceInfo = (data?.device ?? null) as Record<string, unknown> | null;
  const deviceStatus = deviceInfo?.status as string | undefined;

  const handle = async (action: "deploy" | "rollback" | "reset") => {
    try {
      if (action === "deploy") {
        await deploy.mutateAsync(deviceId);
        toast.success("Đã khởi động pipeline OTA");
      } else if (action === "rollback") {
        await rollback.mutateAsync(deviceId);
        toast.success("Đã gửi lệnh rollback");
      } else {
        await reset.mutateAsync(deviceId);
        toast.success("Đã reset trạng thái thiết bị");
      }
      setConfirmAction(null);
      refetch();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Thao tác OTA thất bại");
    }
  };

  const pending = deploy.isPending || rollback.isPending || reset.isPending;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl max-h-[85vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <UploadCloud className="h-5 w-5" />
            OTA — {deviceId}
          </DialogTitle>
        </DialogHeader>

        <div className="space-y-4 pt-2">
          <div className="grid grid-cols-2 gap-3 text-sm">
            <div>
              <div className="text-muted-foreground">Trạng thái thiết bị</div>
              <Badge className={`${getStateVariant(deviceStatus)} border-0 mt-1`}>
                {deviceStatus ?? "—"}
              </Badge>
            </div>
            <div>
              <div className="text-muted-foreground">Firmware hiện tại</div>
              <div className="font-medium mt-1">{data?.latest_version ?? "—"}</div>
            </div>
          </div>

          {deviceStatus === "OTA_FAIL" && (
            <div className="flex items-start gap-2 p-3 rounded-md border border-red-200 bg-red-50 dark:bg-red-950/30 text-sm">
              <ShieldAlert className="h-4 w-4 text-red-600 mt-0.5" />
              <div>
                <div className="font-medium text-red-800 dark:text-red-300">Thiết bị đang kẹt OTA_FAIL</div>
                <div className="text-red-700 dark:text-red-400">
                  Pipeline mới bị chặn cho tới khi reset trạng thái hoặc rollback.
                </div>
              </div>
            </div>
          )}

          <Separator />

          <div className="grid grid-cols-3 gap-2">
            <Button
              size="sm"
              onClick={() => setConfirmAction("deploy")}
              disabled={pending}
              className="gap-1"
            >
              <UploadCloud className="h-4 w-4" />
              Retrain + Deploy
            </Button>
            <Button
              size="sm"
              variant="outline"
              onClick={() => setConfirmAction("rollback")}
              disabled={pending}
              className="gap-1"
            >
              <RotateCcw className="h-4 w-4" />
              Rollback
            </Button>
            <Button
              size="sm"
              variant="outline"
              onClick={() => setConfirmAction("reset")}
              disabled={pending || deviceStatus !== "OTA_FAIL"}
              className="gap-1"
            >
              <RefreshCw className="h-4 w-4" />
              Reset OTA_FAIL
            </Button>
          </div>

          {confirmAction && (
            <div className="p-3 rounded-md border bg-muted/40 text-sm space-y-2">
              <div className="font-medium">Xác nhận thao tác?</div>
              <div className="text-muted-foreground">
                {confirmAction === "deploy" && "Bắt đầu pipeline retrain ML + build firmware + OTA push tới thiết bị."}
                {confirmAction === "rollback" && "Quay về firmware version trước đó. ESP32 sẽ flash lại."}
                {confirmAction === "reset" && "Xóa trạng thái OTA_FAIL để cho phép pipeline mới."}
              </div>
              <div className="flex gap-2 pt-1">
                <Button
                  size="sm"
                  onClick={() => handle(confirmAction)}
                  disabled={pending}
                >
                  {pending && <Loader2 className="h-3 w-3 animate-spin mr-1" />}
                  Xác nhận
                </Button>
                <Button size="sm" variant="ghost" onClick={() => setConfirmAction(null)}>
                  Hủy
                </Button>
              </div>
            </div>
          )}

          <Separator />

          <div>
            <div className="text-sm font-medium mb-2">Deployment gần nhất</div>
            {isLoading ? (
              <div className="text-sm text-muted-foreground">Đang tải...</div>
            ) : latest ? (
              <div className="border rounded-md p-3 text-sm space-y-1">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-xs">{latest.deployment_id}</span>
                  <Badge className={`${getStateVariant(latest.state)} border-0`}>
                    {latest.state ?? "—"}
                  </Badge>
                </div>
                {latest.version && (
                  <div className="text-muted-foreground">Version: {latest.version}</div>
                )}
                {latest.started_at && (
                  <div className="text-muted-foreground text-xs">Bắt đầu: {latest.started_at}</div>
                )}
                {latest.fail_reason && (
                  <div className="text-red-600 text-xs">Lý do: {latest.fail_reason}</div>
                )}
              </div>
            ) : (
              <div className="text-sm text-muted-foreground">Chưa có deployment nào.</div>
            )}
          </div>

          <div>
            <div className="text-sm font-medium mb-2">Releases ({releases.length})</div>
            {releases.length === 0 ? (
              <div className="text-sm text-muted-foreground">Chưa có release nào.</div>
            ) : (
              <div className="border rounded-md divide-y max-h-48 overflow-y-auto">
                {releases.map((r, idx) => (
                  <div key={idx} className="p-2 text-xs flex justify-between gap-2">
                    <div className="font-mono">{r.version ?? r.filename ?? `release-${idx}`}</div>
                    <div className="text-muted-foreground">{r.build_time ?? "—"}</div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
}
