"use client";

import { useQuery } from "@tanstack/react-query";
import { FileText, PenTool, CheckCircle2, Clock, XCircle } from "lucide-react";
import Link from "next/link";

import { tenantApi } from "@/features/tenant/api";
import { extractData } from "@/lib/api";
import { formatCurrency, formatDate } from "@/lib/utils";
import { PageHeader } from "@/components/shared/PageHeader";

import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";

interface TenantContract {
  contract_id: number;
  room_id: number;
  room_number?: string | null;
  start_date: string;
  end_date: string;
  deposit: number;
  status: number;
}

const STATUS_CONFIG: Record<number, { label: string; icon: React.ElementType; className: string }> = {
  0: { label: "Bản nháp", icon: Clock, className: "bg-slate-100 text-slate-700" },
  1: { label: "Chờ bạn ký", icon: PenTool, className: "bg-amber-100 text-amber-800" },
  2: { label: "Hiệu lực", icon: CheckCircle2, className: "bg-green-100 text-green-800" },
  3: { label: "Đã kết thúc", icon: XCircle, className: "bg-gray-100 text-gray-800" },
  4: { label: "Đã hủy", icon: XCircle, className: "bg-red-100 text-red-800" },
};

export default function TenantContractsPage() {
  const { data: contracts, isLoading } = useQuery({
    queryKey: ["tenant", "my-contracts"],
    queryFn: () => tenantApi.myContract().then(extractData<TenantContract[]>),
  });

  return (
    <div className="space-y-6 max-w-3xl animate-fade-in">
      <PageHeader
        title="Hợp đồng của tôi"
        description="Danh sách hợp đồng thuê phòng"
      />

      {isLoading && (
        <div className="space-y-4">
          {[1, 2].map((i) => (
            <Card key={i} className="rounded-2xl">
              <CardContent className="p-6 space-y-3">
                <Skeleton className="h-5 w-40" />
                <Skeleton className="h-4 w-full" />
                <Skeleton className="h-4 w-3/4" />
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {contracts && contracts.length === 0 && (
        <div className="text-center py-12 text-muted-foreground">
          <FileText className="h-10 w-10 mx-auto mb-3 opacity-50" />
          <p>Chưa có hợp đồng nào</p>
        </div>
      )}

      {contracts && contracts.length > 0 && (
        <div className="space-y-4">
          {contracts.map((contract) => {
            const config = STATUS_CONFIG[contract.status] ?? STATUS_CONFIG[0];
            const Icon = config.icon;
            const canSign = contract.status === 1;

            return (
              <Card key={contract.contract_id} className="rounded-2xl">
                <CardHeader className="flex flex-row items-center justify-between pb-3">
                  <CardTitle className="text-base">
                    Hợp đồng #{contract.contract_id}
                  </CardTitle>
                  <Badge className={`border-0 font-medium ${config.className}`}>
                    <Icon className="h-3 w-3 mr-1" />
                    {config.label}
                  </Badge>
                </CardHeader>
                <CardContent>
                  <div className="divide-y text-sm">
                    <div className="flex justify-between py-2">
                      <span className="text-muted-foreground">Phòng</span>
                      <span className="font-medium">
                        {contract.room_number?.trim() || "Không xác định"}
                      </span>
                    </div>
                    <div className="flex justify-between py-2">
                      <span className="text-muted-foreground">Ngày bắt đầu</span>
                      <span>{formatDate(contract.start_date)}</span>
                    </div>
                    <div className="flex justify-between py-2">
                      <span className="text-muted-foreground">Ngày kết thúc</span>
                      <span>{formatDate(contract.end_date)}</span>
                    </div>
                    <div className="flex justify-between py-2">
                      <span className="text-muted-foreground">Tiền cọc</span>
                      <span className="font-medium">{formatCurrency(contract.deposit)}</span>
                    </div>
                  </div>

                  {canSign && (
                    <div className="mt-4 pt-4 border-t">
                      <Link href={`/tenant/sign/${contract.contract_id}`}>
                        <Button className="w-full rounded-xl h-11 text-[15px] font-semibold btn-press tap-target">
                          <PenTool className="mr-2 h-4 w-4" />
                          Ký hợp đồng
                        </Button>
                      </Link>
                    </div>
                  )}
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
}
