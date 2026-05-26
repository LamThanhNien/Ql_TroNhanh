"use client";

import { useState, useCallback } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { toast } from "sonner";
import { Plus } from "lucide-react";

import { tenantApi } from "@/features/tenant/api";
import { extractApiResponse, extractData } from "@/lib/api";
import { formatDate } from "@/lib/utils";
import type { RequestResponse, PaginationMeta } from "@/types";

import { DataTable, Column } from "@/components/shared/DataTable";
import { PageHeader } from "@/components/shared/PageHeader";
import { StatusBadge } from "@/components/shared/StatusBadge";

import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from "@/components/ui/dialog";
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from "@/components/ui/form";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";

// ─── Zod schema ───────────────────────────────────────────────────────────────

const requestSchema = z.object({
  content: z
    .string()
    .min(10, "Nội dung yêu cầu tối thiểu 10 ký tự")
    .max(1000, "Nội dung không được vượt quá 1000 ký tự"),
});

type RequestFormValues = z.infer<typeof requestSchema>;

// ─── Helper ───────────────────────────────────────────────────────────────────

function truncate(text: string, max = 60) {
  if (!text) return "—";
  return text.length > max ? text.slice(0, max) + "..." : text;
}

// ─── Main page ────────────────────────────────────────────────────────────────

export default function TenantRequestsPage() {
  const queryClient = useQueryClient();
  const [page, setPage] = useState(1);
  const [dialogOpen, setDialogOpen] = useState(false);

  // ── Form ──────────────────────────────────────────────────────────────────
  const form = useForm<RequestFormValues>({
    resolver: zodResolver(requestSchema),
    defaultValues: { content: "" },
  });

  // ── Queries ───────────────────────────────────────────────────────────────

  // Fetch paginated requests
  const { data: queryData, isLoading } = useQuery({
    queryKey: ["tenant", "my-requests", page],
    queryFn: () =>
      tenantApi
        .myRequests({ page, page_size: 10 })
        .then(extractApiResponse<RequestResponse[]>),
  });

  const requests: RequestResponse[] =
    (queryData?.data as RequestResponse[]) ?? [];
  const pagination: PaginationMeta | null = queryData?.pagination ?? null;

  // Fetch room_id from my-room (needed for POST body)
  const { data: roomData } = useQuery({
    queryKey: ["tenant", "my-room-id"],
    queryFn: async () => {
      const data = await tenantApi.myRoom().then(extractData<{ room_id: number }>);
      return data.room_id;
    },
    staleTime: 5 * 60 * 1000, // 5 min — rarely changes
  });

  // ── Mutation ──────────────────────────────────────────────────────────────
  const invalidateRequests = useCallback(
    () => queryClient.invalidateQueries({ queryKey: ["tenant", "my-requests"] }),
    [queryClient]
  );

  const createMutation = useMutation({
    mutationFn: (data: { room_id: number; content: string }) =>
      tenantApi.createRequest(data),
    onSuccess: () => {
      toast.success("Yêu cầu đã được gửi thành công");
      invalidateRequests();
      setDialogOpen(false);
      form.reset();
    },
    onError: (err: Error) => {
      toast.error(err.message ?? "Gửi yêu cầu thất bại");
    },
  });

  // ── Handlers ──────────────────────────────────────────────────────────────
  const handleSubmit = (values: RequestFormValues) => {
    if (roomData == null) {
      toast.error("Không thể xác định phòng, vui lòng thử lại");
      return;
    }
    createMutation.mutate({ room_id: roomData, content: values.content });
  };

  const handleOpenDialog = () => {
    form.reset();
    setDialogOpen(true);
  };

  // ── Columns ───────────────────────────────────────────────────────────────
  const columns: Column<RequestResponse>[] = [
    {
      key: "content",
      header: "Nội dung",
      cell: (row) => (
        <span
          className="text-sm max-w-[240px] block"
          title={row.content}
        >
          {truncate(row.content)}
        </span>
      ),
    },
    {
      key: "status",
      header: "Trạng thái",
      cell: (row) => <StatusBadge type="request" status={row.status} />,
    },
    {
      key: "response",
      header: "Phản hồi",
      cell: (row) =>
        row.response ? (
          <span
            className="text-sm text-muted-foreground max-w-[200px] block"
            title={row.response}
          >
            {truncate(row.response, 50)}
          </span>
        ) : (
          <span className="text-muted-foreground text-sm">—</span>
        ),
    },
    {
      key: "created_date",
      header: "Ngày gửi",
      cell: (row) =>
        row.created_date ? (
          <span className="text-sm">{formatDate(row.created_date)}</span>
        ) : (
          <span className="text-muted-foreground">—</span>
        ),
    },
  ];

  // ── Render ────────────────────────────────────────────────────────────────
  return (
    <div className="space-y-6 animate-fade-in">
      <PageHeader
        title="Yêu cầu của tôi"
        description="Theo dõi và gửi yêu cầu hỗ trợ đến chủ trọ"
        action={
          <Button className="rounded-xl h-11 text-[15px] font-semibold btn-press tap-target" onClick={handleOpenDialog}>
            <Plus className="mr-2 h-4 w-4" />
            Gửi yêu cầu
          </Button>
        }
      />

      <DataTable<RequestResponse>
        columns={columns}
        data={requests}
        loading={isLoading}
        pagination={pagination}
        onPageChange={(p) => setPage(p)}
        keyExtractor={(r) => r.request_id}
        emptyMessage="Bạn chưa có yêu cầu nào"
      />

      {/* Create request dialog */}
      <Dialog
        open={dialogOpen}
        onOpenChange={(open) => {
          setDialogOpen(open);
          if (!open) form.reset();
        }}
      >
        <DialogContent className="sm:max-w-[480px]">
          <DialogHeader>
            <DialogTitle>Gửi yêu cầu</DialogTitle>
          </DialogHeader>

          <Form {...form}>
            <form
              onSubmit={form.handleSubmit(handleSubmit)}
              className="space-y-4"
            >
              <FormField
                control={form.control}
                name="content"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>
                      Nội dung yêu cầu{" "}
                      <span className="text-destructive">*</span>
                    </FormLabel>
                    <FormControl>
                      <Textarea
                        className="rounded-xl text-[15px]"
                        placeholder="Mô tả yêu cầu của bạn (tối thiểu 10 ký tự)..."
                        rows={5}
                        {...field}
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <DialogFooter className="gap-2">
                <Button
                  type="button"
                  variant="outline"
                  className="rounded-xl h-11 text-[15px] font-semibold btn-press tap-target"
                  onClick={() => setDialogOpen(false)}
                  disabled={createMutation.isPending}
                >
                  Hủy
                </Button>
                {roomData == null && (
                  <p className="text-xs text-destructive mr-auto">
                    Bạn chưa có phòng thuê, không thể gửi yêu cầu.
                  </p>
                )}
                <Button
                  type="submit"
                  className="rounded-xl h-11 text-[15px] font-semibold btn-press tap-target"
                  disabled={createMutation.isPending || roomData == null}
                >
                  {createMutation.isPending ? "Đang gửi..." : "Gửi yêu cầu"}
                </Button>
              </DialogFooter>
            </form>
          </Form>
        </DialogContent>
      </Dialog>
    </div>
  );
}
