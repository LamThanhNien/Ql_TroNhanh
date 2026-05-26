"use client";

import { useQuery } from "@tanstack/react-query";
import {
  BedDouble,
  FileText,
  Settings2,
  Zap,
  AlertCircle,
  PenTool,
  Receipt,
  MessageSquare,
  User,
} from "lucide-react";

import Link from "next/link";
import { tenantApi } from "@/features/tenant/api";
import { extractData } from "@/lib/api";
import { formatCurrency, formatDate } from "@/lib/utils";
import { PageHeader } from "@/components/shared/PageHeader";
import { StatusBadge } from "@/components/shared/StatusBadge";

import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  CardDescription,
} from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { Separator } from "@/components/ui/separator";

// ─── Types ────────────────────────────────────────────────────────────────────

interface RoomService {
  name: string;
  unit_price: number;
  unit?: string;
}

interface RoomContract {
  contract_id: number;
  start_date: string;
  end_date: string;
  deposit: number;
  status: number;
}

interface CurrentUtility {
  month: number;
  year: number;
  electric_usage?: number;
  water_usage?: number;
}

interface MyRoomData {
  room_id: number;
  room_number: string;
  price: number;
  area?: number;
  description?: string;
  contract: RoomContract;
  services: RoomService[];
  current_utility: CurrentUtility | null;
}

// ─── Loading skeleton ─────────────────────────────────────────────────────────

function RoomSkeleton() {
  return (
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
      {[1, 2, 3, 4].map((i) => (
        <Card key={i} className={i === 1 ? "lg:col-span-2" : ""}>
          <CardHeader>
            <Skeleton className="h-5 w-40" />
          </CardHeader>
          <CardContent className="space-y-3">
            <Skeleton className="h-4 w-full" />
            <Skeleton className="h-4 w-3/4" />
            <Skeleton className="h-4 w-1/2" />
          </CardContent>
        </Card>
      ))}
    </div>
  );
}

// ─── Error state ──────────────────────────────────────────────────────────────

function ErrorState({ message }: { message: string }) {
  return (
    <div className="flex flex-col items-center justify-center py-16 gap-3 text-muted-foreground">
      <AlertCircle className="h-10 w-10 text-destructive" />
      <p className="text-sm">{message}</p>
    </div>
  );
}

// ─── Info row helper ──────────────────────────────────────────────────────────

function InfoRow({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="flex justify-between py-2 text-sm">
      <span className="text-muted-foreground">{label}</span>
      <span className="font-medium text-right">{value}</span>
    </div>
  );
}

// ─── Main page ────────────────────────────────────────────────────────────────

export default function TenantRoomPage() {
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["tenant", "my-room"],
    queryFn: () => tenantApi.myRoom().then(extractData<MyRoomData>),
    retry: 1,
  });

  return (
    <div className="space-y-6 animate-fade-in">
      <PageHeader
        title="Phòng của tôi"
        description="Thông tin phòng, hợp đồng và dịch vụ hiện tại"
      />

      {isLoading && <RoomSkeleton />}

      {isError && (
        <ErrorState
          message={
            error instanceof Error
              ? error.message
              : "Không thể tải thông tin phòng"
          }
        />
      )}

      {data && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <Card className="lg:col-span-2 rounded-2xl">
            <CardHeader className="pb-3">
              <CardTitle className="text-base">Thao tác nhanh</CardTitle>
              <CardDescription>Làm nhanh các bước thường dùng mỗi ngày.</CardDescription>
            </CardHeader>
            <CardContent className="grid grid-cols-1 gap-2 sm:grid-cols-2">
              <Link href="/tenant/bills">
                <Button variant="outline" className="w-full justify-start rounded-xl h-11 text-[15px] font-semibold btn-press tap-target">
                  <Receipt className="h-4 w-4" />
                  Xem hóa đơn
                </Button>
              </Link>
              <Link href="/tenant/requests">
                <Button variant="outline" className="w-full justify-start rounded-xl h-11 text-[15px] font-semibold btn-press tap-target">
                  <MessageSquare className="h-4 w-4" />
                  Gửi yêu cầu hỗ trợ
                </Button>
              </Link>
              <Link href="/tenant/profile">
                <Button variant="outline" className="w-full justify-start rounded-xl h-11 text-[15px] font-semibold btn-press tap-target">
                  <User className="h-4 w-4" />
                  Cập nhật hồ sơ
                </Button>
              </Link>
              {data.contract.status === 1 ? (
                <Link href={`/tenant/sign/${data.contract.contract_id}`}>
                  <Button className="w-full justify-start rounded-xl h-11 text-[15px] font-semibold btn-press tap-target">
                    <PenTool className="h-4 w-4" />
                    Ký hợp đồng ngay
                  </Button>
                </Link>
              ) : data.contract.status === 0 ? (
                <Button variant="secondary" className="w-full justify-start rounded-xl h-11 text-[15px] font-semibold btn-press tap-target" disabled>
                  <PenTool className="h-4 w-4" />
                  Chờ chủ trọ ký trước
                </Button>
              ) : (
                <Button variant="secondary" className="w-full justify-start rounded-xl h-11 text-[15px] font-semibold btn-press tap-target" disabled>
                  <PenTool className="h-4 w-4" />
                  Hợp đồng đã xử lý
                </Button>
              )}
            </CardContent>
          </Card>

          {/* ── Room info ───────────────────────────────────────────────────── */}
          <Card className="rounded-2xl">
            <CardHeader className="flex flex-row items-center gap-3 pb-3">
              <div className="flex h-9 w-9 items-center justify-center rounded-full bg-primary/10">
                <BedDouble className="h-5 w-5 text-primary" />
              </div>
              <CardTitle className="text-base">Thông tin phòng</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="divide-y">
                <InfoRow label="Số phòng" value={data.room_number} />
                <InfoRow
                  label="Giá thuê"
                  value={formatCurrency(data.price) + " / tháng"}
                />
                {data.area != null && (
                  <InfoRow label="Diện tích" value={`${data.area} m²`} />
                )}
                {data.description && (
                  <InfoRow label="Mô tả" value={data.description} />
                )}
              </div>
            </CardContent>
          </Card>

          {/* ── Contract ────────────────────────────────────────────────────── */}
          <Card className="rounded-2xl">
            <CardHeader className="flex flex-row items-center gap-3 pb-3">
              <div className="flex h-9 w-9 items-center justify-center rounded-full bg-primary/10">
                <FileText className="h-5 w-5 text-primary" />
              </div>
              <CardTitle className="text-base">Hợp đồng thuê</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="divide-y">
                <InfoRow
                  label="Mã hợp đồng"
                  value={`#${data.contract.contract_id}`}
                />
                <InfoRow
                  label="Ngày bắt đầu"
                  value={formatDate(data.contract.start_date)}
                />
                <InfoRow
                  label="Ngày kết thúc"
                  value={formatDate(data.contract.end_date)}
                />
                <InfoRow
                  label="Tiền đặt cọc"
                  value={formatCurrency(data.contract.deposit)}
                />
                <div className="flex justify-between items-center py-2 text-sm">
                  <span className="text-muted-foreground">Trạng thái</span>
                  <StatusBadge type="contract" status={data.contract.status} />
                </div>
              </div>
              {data.contract.status === 0 && (
                <div className="mt-4 pt-4 border-t">
                  <p className="text-sm text-muted-foreground text-center">
                    Hợp đồng đang chờ chủ trọ ký. Bạn sẽ ký sau khi chủ trọ hoàn tất.
                  </p>
                </div>
              )}
              {data.contract.status === 1 && (
                <div className="mt-4 pt-4 border-t">
                  <Link href={`/tenant/sign/${data.contract.contract_id}`}>
                    <Button className="w-full rounded-xl h-11 text-[15px] font-semibold btn-press tap-target">
                      <PenTool className="mr-2 h-4 w-4" />
                      Ký hợp đồng
                    </Button>
                  </Link>
                </div>
              )}
            </CardContent>
          </Card>

          {/* ── Services ────────────────────────────────────────────────────── */}
          <Card className="rounded-2xl">
            <CardHeader className="flex flex-row items-center gap-3 pb-3">
              <div className="flex h-9 w-9 items-center justify-center rounded-full bg-primary/10">
                <Settings2 className="h-5 w-5 text-primary" />
              </div>
              <CardTitle className="text-base">Dịch vụ đăng ký</CardTitle>
            </CardHeader>
            <CardContent>
              {data.services.length === 0 ? (
                <p className="text-sm text-muted-foreground py-2">
                  Chưa có dịch vụ nào
                </p>
              ) : (
                <div className="divide-y">
                  {data.services.map((svc, idx) => (
                    <div
                      key={idx}
                      className="flex justify-between items-center py-2 text-sm"
                    >
                      <span className="text-muted-foreground">{svc.name}</span>
                      <span className="font-medium">
                        {formatCurrency(svc.unit_price)}
                        {svc.unit ? ` / ${svc.unit}` : ""}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>

          {/* ── Current utility ─────────────────────────────────────────────── */}
          <Card className="rounded-2xl">
            <CardHeader className="flex flex-row items-center gap-3 pb-3">
              <div className="flex h-9 w-9 items-center justify-center rounded-full bg-primary/10">
                <Zap className="h-5 w-5 text-primary" />
              </div>
              <CardTitle className="text-base">Điện nước tháng này</CardTitle>
            </CardHeader>
            <CardContent>
              {data.current_utility == null ? (
                <p className="text-sm text-muted-foreground py-2">
                  Chưa có dữ liệu điện nước tháng này
                </p>
              ) : (
                <div className="divide-y">
                  <InfoRow
                    label="Kỳ"
                    value={`Tháng ${String(data.current_utility.month).padStart(2, "0")}/${data.current_utility.year}`}
                  />
                  <InfoRow
                    label="Điện sử dụng"
                    value={
                      data.current_utility.electric_usage != null
                        ? `${data.current_utility.electric_usage} kWh`
                        : "—"
                    }
                  />
                  <InfoRow
                    label="Nước sử dụng"
                    value={
                      data.current_utility.water_usage != null
                        ? `${data.current_utility.water_usage} m³`
                        : "—"
                    }
                  />
                </div>
              )}
            </CardContent>
          </Card>

          <div className="lg:col-span-2">
            <Separator />
          </div>
          <p className="text-xs text-muted-foreground pb-4 lg:col-span-2">
            Để được hỗ trợ hoặc có thắc mắc, vui lòng gửi yêu cầu qua mục{" "}
            <strong>Yêu cầu</strong>.
          </p>
        </div>
      )}
    </div>
  );
}
