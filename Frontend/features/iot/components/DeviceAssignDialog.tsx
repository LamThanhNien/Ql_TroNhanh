"use client";

import { useEffect, useState } from "react";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Link2 } from "lucide-react";
import { toast } from "sonner";
import { useAssignDevice } from "../hooks";
import type { IotDevice } from "../types";
import type { RoomResponse } from "@/features/rooms/types";
import { useAuth } from "@/lib/auth";
import { adminApi, type LandlordSummary } from "@/features/admin/api";
import { api } from "@/lib/api";

interface Props {
  devices: IotDevice[];
  rooms: RoomResponse[];
  assignmentEnabled: boolean;
  disabledReason: "no_landlord" | "landlord_disabled" | null;
}

interface AdminLandlordRoom {
  room_id: number;
  room_number: string;
  status: number;
  landlord_account_id: number;
}

export function DeviceAssignDialog({ devices, rooms, assignmentEnabled, disabledReason }: Props) {
  const { isAdmin, impersonate } = useAuth();
  const adminRole = isAdmin();
  const adminUnscoped = adminRole && !impersonate;

  const [open, setOpen] = useState(false);
  const [deviceId, setDeviceId] = useState("");
  const [landlordId, setLandlordId] = useState("");
  const [roomId, setRoomId] = useState("");
  const [label, setLabel] = useState("");
  const [landlords, setLandlords] = useState<LandlordSummary[]>([]);
  const [adminRooms, setAdminRooms] = useState<AdminLandlordRoom[]>([]);
  const assign = useAssignDevice();

  const unassignedDevices = devices.filter((device) => !device.room_id);

  useEffect(() => {
    if (!open || !adminUnscoped) return;
    adminApi
      .listLandlords({ status: 1, page_size: 200 })
      .then((r) => setLandlords((r.data as unknown as { items: LandlordSummary[] }).items ?? []))
      .catch(() => setLandlords([]));
  }, [open, adminUnscoped]);

  useEffect(() => {
    if (!adminUnscoped || !landlordId) {
      setAdminRooms([]);
      setRoomId("");
      return;
    }
    api
      .get<AdminLandlordRoom[]>(`/admin/landlords/${landlordId}/rooms`)
      .then((r) => setAdminRooms(r.data ?? []))
      .catch(() => setAdminRooms([]));
  }, [adminUnscoped, landlordId]);

  const roomOptions: { id: number; label: string }[] = adminUnscoped
    ? adminRooms.map((r) => ({ id: r.room_id, label: r.room_number }))
    : rooms.map((r) => ({ id: r.room_id, label: r.room_number }));

  const scopeLabel = impersonate
    ? "(đang hỗ trợ chủ trọ)"
    : adminUnscoped
    ? "(admin)"
    : "(tài khoản hiện tại)";

  const tooltipText =
    disabledReason === "no_landlord"
      ? "Chưa có tài khoản chủ trọ — không thể gán thiết bị"
      : disabledReason === "landlord_disabled"
      ? "IoT đã tắt cho chủ trọ. Bật trong /accounts trước khi gán."
      : "";

  const handleSubmit = async () => {
    if (!deviceId || !roomId) return;
    if (adminUnscoped && !landlordId) {
      toast.error("Chọn chủ trọ trước khi gán thiết bị");
      return;
    }

    try {
      await assign.mutateAsync({
        device_id: deviceId,
        room_id: Number(roomId),
        label: label || undefined,
      });
      toast.success("Gán thiết bị thành công");
      setOpen(false);
      setDeviceId("");
      setLandlordId("");
      setRoomId("");
      setLabel("");
    } catch (error) {
      toast.error(
        error instanceof Error ? error.message : "Không thể gán thiết bị"
      );
    }
  };

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button
          size="sm"
          className="gap-2"
          disabled={!assignmentEnabled && !adminUnscoped}
          title={adminUnscoped ? "" : tooltipText}
        >
          <Link2 className="h-4 w-4" />
          Gán thiết bị
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>
            Gán thiết bị IoT vào phòng {scopeLabel && <span className="text-xs font-normal text-muted-foreground">{scopeLabel}</span>}
          </DialogTitle>
        </DialogHeader>
        <div className="space-y-4 pt-2">
          <div className="space-y-2">
            <Label>Thiết bị</Label>
            <Select value={deviceId} onValueChange={setDeviceId}>
              <SelectTrigger>
                <SelectValue placeholder="Chọn thiết bị" />
              </SelectTrigger>
              <SelectContent>
                {unassignedDevices.map((device) => (
                  <SelectItem key={device.device_id} value={device.device_id}>
                    {device.device_id} {device.is_online ? "(Trực tuyến)" : "(Ngoại tuyến)"}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          {adminUnscoped && (
            <div className="space-y-2">
              <Label>Chủ trọ</Label>
              <Select value={landlordId} onValueChange={setLandlordId}>
                <SelectTrigger>
                  <SelectValue placeholder="Chọn chủ trọ" />
                </SelectTrigger>
                <SelectContent>
                  {landlords.map((l) => (
                    <SelectItem key={l.account_id} value={String(l.account_id)}>
                      {l.full_name} (@{l.username})
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <p className="text-xs text-muted-foreground">
                Admin gán trực tiếp — không cần vào chế độ hỗ trợ chủ trọ.
                Danh sách phòng dưới đây lọc theo chủ trọ đã chọn.
              </p>
            </div>
          )}
          <div className="space-y-2">
            <Label>Phòng</Label>
            <Select value={roomId} onValueChange={setRoomId} disabled={adminUnscoped && !landlordId}>
              <SelectTrigger>
                <SelectValue placeholder={adminUnscoped && !landlordId ? "Chọn chủ trọ trước" : "Chọn phòng"} />
              </SelectTrigger>
              <SelectContent>
                {roomOptions.map((room) => (
                  <SelectItem key={room.id} value={String(room.id)}>
                    {room.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div className="space-y-2">
            <Label>Nhãn (tùy chọn)</Label>
            <Input
              value={label}
              onChange={(e) => setLabel(e.target.value)}
              placeholder="Ví dụ: Công tơ phòng 101"
            />
          </div>
          <Button
            onClick={handleSubmit}
            disabled={!deviceId || !roomId || assign.isPending}
            className="w-full"
          >
            {assign.isPending ? "Đang xử lý..." : "Gán thiết bị"}
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
