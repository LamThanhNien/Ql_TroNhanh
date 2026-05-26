"use client";

import type { RequestResponse } from "@/features/requests/types";
import { formatDate } from "@/lib/utils";
import { StatusBadge } from "@/components/shared/StatusBadge";

import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
} from "@/components/ui/sheet";

// ─── Props ──────────────────────────────────────────────────────────────────────

interface RequestDetailSheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  request: RequestResponse | null;
}

// ─── Component ──────────────────────────────────────────────────────────────────

export function RequestDetailSheet({
  open,
  onOpenChange,
  request,
}: RequestDetailSheetProps) {
  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent className="w-full sm:max-w-lg overflow-y-auto">
        <SheetHeader>
          <SheetTitle>
            Chi tiết yêu cầu{" "}
            {request ? `#${request.request_id}` : ""}
          </SheetTitle>
        </SheetHeader>
        {request && (
          <div className="mt-6 space-y-5 text-sm">
            {/* Meta grid */}
            <div className="grid grid-cols-2 gap-4">
              <div>
                <p className="text-muted-foreground">ID yêu cầu</p>
                <p className="font-medium">#{request.request_id}</p>
              </div>
              <div>
                <p className="text-muted-foreground">Trạng thái</p>
                <div className="mt-1">
                  <StatusBadge type="request" status={request.status} />
                </div>
              </div>
              <div>
                <p className="text-muted-foreground">Khách thuê</p>
                <p className="font-medium">
                  {request.customer_name?.trim() || "Không xác định"}
                </p>
              </div>
              <div>
                <p className="text-muted-foreground">Phòng</p>
                <p className="font-medium">
                  {request.room_number?.trim() || "Không xác định"}
                </p>
              </div>
              {request.created_date && (
                <div className="col-span-2">
                  <p className="text-muted-foreground">Ngày tạo</p>
                  <p className="font-medium">
                    {formatDate(request.created_date)}
                  </p>
                </div>
              )}
            </div>

            {/* Full content */}
            <div>
              <p className="text-muted-foreground mb-1 font-medium">
                Nội dung yêu cầu
              </p>
              <div className="rounded-md border bg-muted/40 px-3 py-3 text-sm leading-relaxed whitespace-pre-wrap">
                {request.content}
              </div>
            </div>

            {/* Response */}
            <div>
              <p className="text-muted-foreground mb-1 font-medium">
                Phản hồi
              </p>
              {request.response ? (
                <div className="rounded-md border bg-muted/40 px-3 py-3 text-sm leading-relaxed whitespace-pre-wrap">
                  {request.response}
                </div>
              ) : (
                <p className="text-muted-foreground italic">
                  Chưa có phản hồi
                </p>
              )}
            </div>
          </div>
        )}
      </SheetContent>
    </Sheet>
  );
}
