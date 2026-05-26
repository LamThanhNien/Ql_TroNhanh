"use client";

import { useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { ArrowLeft, FileDown, CheckCircle2, XCircle, UserPlus } from "lucide-react";

import { residenceApi, type Declaration } from "@/features/residence/api";
import { extractApiResponse } from "@/lib/api";
import { api } from "@/lib/api";

import { PageHeader } from "@/components/shared/PageHeader";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { Checkbox } from "@/components/ui/checkbox";
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select, SelectTrigger, SelectValue, SelectContent, SelectItem,
} from "@/components/ui/select";

const REL_OPTIONS = [
  { value: "THUÊ", label: "Người thuê" },
  { value: "VỢ_CHỒNG", label: "Vợ/chồng" },
  { value: "CON", label: "Con" },
  { value: "CHỦ_HỘ", label: "Chủ hộ" },
  { value: "KHÁC", label: "Khác" },
];

function statusLabel(s: Declaration["status"]) {
  return {
    DRAFT: "Nháp",
    SUBMITTED: "Đã nộp",
    CONFIRMED: "Đã xác nhận",
    EXPIRED: "Hết hạn",
  }[s] ?? s;
}

export default function ResidenceDetailPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const qc = useQueryClient();
  const id = Number(params.id);
  const idIsValid = Number.isFinite(id) && id > 0;

  const [addOpen, setAddOpen] = useState(false);
  const [customerId, setCustomerId] = useState("");
  const [relationship, setRelationship] = useState("THUÊ");
  const [confirmNote, setConfirmNote] = useState("");

  const { data, isLoading } = useQuery({
    queryKey: ["residence", "detail", id],
    queryFn: () => residenceApi.get(id).then(extractApiResponse<Declaration>),
    enabled: idIsValid,
  });
  const decl: Declaration | null = (data?.data as Declaration) ?? null;

  const { data: customersData } = useQuery({
    queryKey: ["customers", "all-simple"],
    queryFn: () => api.get<{ data: Array<{ customer_id: number; full_name: string; cccd: string | null }> }>(
      "/customers", { params: { page: 1, page_size: 200 } }
    ).then((r) => r.data),
  });
  const customers = (customersData?.data as Array<{ customer_id: number; full_name: string; cccd: string | null }>) ?? [];

  // Hide customers already in this declaration so the picker can't produce a
  // server-rejected duplicate.
  const occupantIds = new Set((decl?.occupants ?? []).map((o) => o.customer_id));
  const pickableCustomers = customers.filter((c) => !occupantIds.has(c.customer_id));

  const addMutation = useMutation({
    mutationFn: () =>
      residenceApi.addOccupant(id, {
        customer_id: Number(customerId),
        relationship_to_host: relationship,
        already_registered_elsewhere: false,
        confirmation_note: confirmNote || null,
      }),
    onSuccess: () => {
      toast.success("Đã thêm người vào tờ khai");
      qc.invalidateQueries({ queryKey: ["residence"] });
      setAddOpen(false);
      setCustomerId("");
      setRelationship("THUÊ");
      setConfirmNote("");
    },
    onError: (e: Error) =>
      toast.error(e.message || "Không thể thêm người vào tờ khai"),
  });

  const markMutation = useMutation({
    mutationFn: ({ occId, already }: { occId: number; already: boolean }) =>
      residenceApi.markOccupant(id, occId, { already_registered: already }),
    onSuccess: () => {
      toast.success("Đã cập nhật");
      qc.invalidateQueries({ queryKey: ["residence", "detail", id] });
    },
    onError: (e: Error) => toast.error(e.message || "Cập nhật thất bại"),
  });

  const finalizeMutation = useMutation({
    mutationFn: () => residenceApi.finalize(id),
    onSuccess: () => {
      toast.success("Đã tạo CT01 PDF");
      qc.invalidateQueries({ queryKey: ["residence"] });
      qc.invalidateQueries({ queryKey: ["residence", "detail", id] });
    },
    onError: (e: Error) => toast.error(e.message || "Hoàn tất thất bại"),
  });

  // Authenticated PDF download — plain <a href> won't carry the JWT header.
  const downloadPdfMutation = useMutation({
    mutationFn: async () => {
      const res = await api.get(
        `/residence/declarations/${id}/ct01.pdf`,
        { responseType: "blob" },
      );
      return res.data as Blob;
    },
    onSuccess: (blob: Blob) => {
      const url = URL.createObjectURL(
        new Blob([blob], { type: "application/pdf" })
      );
      window.open(url, "_blank", "noopener");
      // Browser keeps the blob URL alive until the new tab loads.
      setTimeout(() => URL.revokeObjectURL(url), 60_000);
    },
    onError: (e: Error) =>
      toast.error(e.message || "Không tải được file PDF"),
  });

  if (!idIsValid) return <p className="text-center text-muted-foreground">URL tờ khai không hợp lệ</p>;
  if (isLoading) return <Skeleton className="h-96 rounded-xl" />;
  if (!decl) return <p className="text-center text-muted-foreground">Không tìm thấy tờ khai</p>;

  const canFinalize = decl.status === "DRAFT" && decl.occupants.length >= 1;
  const canEditRegistration = decl.status === "SUBMITTED" || decl.status === "CONFIRMED";

  return (
    <div className="space-y-6 animate-fade-in">
      <PageHeader
        title={`Tờ khai CT01 #${decl.declaration_id}`}
        description={`Phòng ${decl.room_number} · ${statusLabel(decl.status)} · ${decl.occupants.length} người`}
        action={
          <Button
            variant="outline"
            onClick={() => {
              if (typeof window !== "undefined" && window.history.length > 1) {
                router.back();
              } else {
                router.push("/customers");
              }
            }}
          >
            <ArrowLeft className="h-4 w-4 mr-2" /> Quay lại
          </Button>
        }
      />

      <div className="flex flex-wrap gap-2">
        {decl.status === "DRAFT" && (
          <Button onClick={() => setAddOpen(true)}>
            <UserPlus className="h-4 w-4 mr-2" /> Thêm người vào tờ khai
          </Button>
        )}
        {decl.status === "DRAFT" && (
          <Button
            variant="default"
            disabled={!canFinalize || finalizeMutation.isPending}
            onClick={() => finalizeMutation.mutate()}
          >
            {finalizeMutation.isPending ? "Đang tạo..." : "Hoàn tất & tạo CT01"}
          </Button>
        )}
        {decl.ct01_pdf_path && (
          <Button
            variant="outline"
            disabled={downloadPdfMutation.isPending}
            onClick={() => downloadPdfMutation.mutate()}
          >
            <FileDown className="h-4 w-4 mr-2" />
            {downloadPdfMutation.isPending ? "Đang tải..." : "Tải PDF CT01"}
          </Button>
        )}
      </div>

      {decl.occupants.length === 0 && (
        <Card>
          <CardContent className="py-10 text-center text-sm text-muted-foreground">
            Chưa có người nào trong tờ khai. Thêm người để tạo CT01.
          </CardContent>
        </Card>
      )}

      <div className="grid gap-3 md:grid-cols-2">
        {decl.occupants.map((o) => (
          <Card key={o.occupant_id}>
            <CardContent className="p-4 space-y-3">
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0 flex-1">
                  <p className="font-semibold truncate">{o.full_name}</p>
                  <p className="text-xs text-muted-foreground">
                    CCCD: {o.cccd || "—"} · {o.gender || "—"} · {o.date_of_birth || "—"}
                  </p>
                  {o.permanent_address && (
                    <p className="text-xs text-muted-foreground truncate mt-1">
                      TT: {o.permanent_address}
                    </p>
                  )}
                </div>
                <Badge variant="outline" className="text-xs">
                  {REL_OPTIONS.find((r) => r.value === o.relationship_to_host)?.label ?? o.relationship_to_host}
                </Badge>
              </div>

              <div className="flex items-center justify-between pt-2 border-t">
                <div className="flex items-center gap-2">
                  {o.already_registered_elsewhere ? (
                    <CheckCircle2 className="h-4 w-4 text-green-600" />
                  ) : (
                    <XCircle className="h-4 w-4 text-muted-foreground" />
                  )}
                  <span className="text-[13px]">
                    {o.already_registered_elsewhere ? "Đã đăng ký tạm trú" : "Chưa đăng ký"}
                  </span>
                </div>
                {canEditRegistration && (
                  <Checkbox
                    checked={o.already_registered_elsewhere}
                    disabled={markMutation.isPending}
                    onCheckedChange={(checked) =>
                      markMutation.mutate({ occId: o.occupant_id, already: Boolean(checked) })
                    }
                  />
                )}
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {decl.status === "DRAFT" && (
        <p className="text-xs text-muted-foreground">
          Tờ khai đang ở trạng thái <b>Nháp</b>. Thêm đầy đủ người ở rồi bấm
          <b> Hoàn tất &amp; tạo CT01</b> để nộp. Chỉ sau khi nộp mới có thể tick
          xác nhận từng người đã đăng ký với cơ quan công an.
        </p>
      )}

      {/* Add occupant dialog */}
      <Dialog open={addOpen} onOpenChange={setAddOpen}>
        <DialogContent className="sm:max-w-[520px]">
          <DialogHeader>
            <DialogTitle>Thêm người vào tờ khai</DialogTitle>
          </DialogHeader>
          <div className="space-y-4">
            <div className="space-y-2">
              <Label>Khách thuê <span className="text-destructive">*</span></Label>
              <Select value={customerId} onValueChange={setCustomerId}>
                <SelectTrigger>
                  <SelectValue placeholder="Chọn khách thuê..." />
                </SelectTrigger>
                <SelectContent>
                  {pickableCustomers.map((c) => (
                    <SelectItem key={c.customer_id} value={String(c.customer_id)}>
                      {c.full_name} {c.cccd ? `· ${c.cccd}` : ""}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <p className="text-[11px] text-muted-foreground">
                Khách đã có trong tờ khai khác đang hiệu lực sẽ bị từ chối.
              </p>
            </div>

            <div className="space-y-2">
              <Label>Quan hệ với chủ hộ</Label>
              <Select value={relationship} onValueChange={setRelationship}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {REL_OPTIONS.map((r) => (
                    <SelectItem key={r.value} value={r.value}>{r.label}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-2">
              <Label>Ghi chú</Label>
              <Input
                value={confirmNote}
                onChange={(e) => setConfirmNote(e.target.value)}
                placeholder="Tùy chọn..."
              />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setAddOpen(false)}>Hủy</Button>
            <Button
              onClick={() => addMutation.mutate()}
              disabled={!customerId || addMutation.isPending}
            >
              {addMutation.isPending ? "Đang thêm..." : "Thêm"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
