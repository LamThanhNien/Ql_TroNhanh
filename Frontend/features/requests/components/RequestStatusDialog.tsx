"use client";

import { useState } from "react";

import type { RequestResponse } from "@/features/requests/types";

import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from "@/components/ui/dialog";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";

const UPDATE_STATUS_OPTIONS = [
  { value: "0", label: "Chờ xử lý" },
  { value: "1", label: "Đang xử lý" },
  { value: "2", label: "Hoàn thành" },
  { value: "3", label: "Từ chối" },
] as const;

function getAllowedNextStatuses(currentStatus: number): number[] {
  switch (currentStatus) {
    case 0: return [1, 3]; // Chờ xử lý → Đang xử lý or Từ chối
    case 1: return [2, 3]; // Đang xử lý → Hoàn thành or Từ chối
    case 2: return [];     // Hoàn thành → terminal, no transitions
    case 3: return [];     // Từ chối → terminal, no transitions
    default: return [];
  }
}

interface RequestStatusDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  request: RequestResponse | null;
  onSubmit: (data: { id: number; status: number; response?: string }) => void;
  isPending: boolean;
}

interface RequestStatusDialogBodyProps {
  request: RequestResponse;
  onOpenChange: (open: boolean) => void;
  onSubmit: (data: { id: number; status: number; response?: string }) => void;
  isPending: boolean;
}

export function RequestStatusDialog({
  open,
  onOpenChange,
  request,
  onSubmit,
  isPending,
}: RequestStatusDialogProps) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      {open && request ? (
        <RequestStatusDialogBody
          key={`${request.request_id}-${request.status}-${request.response ?? ""}`}
          request={request}
          onOpenChange={onOpenChange}
          onSubmit={onSubmit}
          isPending={isPending}
        />
      ) : null}
    </Dialog>
  );
}

function RequestStatusDialogBody({
  request,
  onOpenChange,
  onSubmit,
  isPending,
}: RequestStatusDialogBodyProps) {
  const allowedValues = getAllowedNextStatuses(request.status);
  const filteredOptions = UPDATE_STATUS_OPTIONS.filter((option) =>
    allowedValues.includes(Number(option.value)),
  );
  const isTerminal = allowedValues.length === 0;

  const [newStatus, setNewStatus] = useState<string>(() =>
    allowedValues.length > 0 ? String(allowedValues[0]) : String(request.status),
  );
  const [responseText, setResponseText] = useState<string>(() => request.response ?? "");

  const handleSubmit = () => {
    onSubmit({
      id: request.request_id,
      status: Number(newStatus),
      response: responseText.trim() || undefined,
    });
  };

  return (
    <DialogContent className="rounded-2xl sm:max-w-[440px]">
      <DialogHeader>
        <DialogTitle>Cập nhật trạng thái yêu cầu #{request.request_id}</DialogTitle>
      </DialogHeader>
      <div className="space-y-4 py-2">
        <div className="rounded-md bg-muted px-3 py-2 text-sm text-muted-foreground">
          <p className="mb-1 font-medium text-foreground">Nội dung yêu cầu:</p>
          <p>{request.content}</p>
        </div>

        <div className="space-y-2">
          <Label htmlFor="new-status" className="text-[13px] font-semibold">Trạng thái mới</Label>
          {isTerminal ? (
            <div className="rounded-md bg-muted px-3 py-2 text-sm text-muted-foreground">
              Yêu cầu đã ở trạng thái cuối, không thể thay đổi.
            </div>
          ) : (
            <Select value={newStatus} onValueChange={setNewStatus}>
              <SelectTrigger id="new-status" className="rounded-xl h-12 text-[15px]">
                <SelectValue placeholder="Chọn trạng thái" />
              </SelectTrigger>
              <SelectContent>
                {filteredOptions.map((option) => (
                  <SelectItem key={option.value} value={option.value}>
                    {option.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          )}
        </div>

        <div className="space-y-2">
          <Label htmlFor="response-text" className="text-[13px] font-semibold">Phản hồi</Label>
          <Textarea
            id="response-text"
            placeholder="Nhập phản hồi cho khách thuê (không bắt buộc)"
            value={responseText}
            onChange={(event) => setResponseText(event.target.value)}
            rows={4} className="rounded-xl text-[15px] border-2" />
        </div>
      </div>
      <DialogFooter>
        <Button variant="outline" onClick={() => onOpenChange(false)} disabled={isPending} className="rounded-xl h-11 text-[15px] font-semibold btn-press">
          Hủy
        </Button>
        <Button onClick={handleSubmit} disabled={isPending || isTerminal} className="rounded-xl h-11 text-[15px] font-semibold btn-press">
          {isPending ? "Đang lưu..." : "Cập nhật"}
        </Button>
      </DialogFooter>
    </DialogContent>
  );
}
