"use client";

import { useQuery } from "@tanstack/react-query";
import { Home as HomeIcon, FileDown, CheckCircle2, XCircle, Info } from "lucide-react";

import { residenceApi, type Declaration } from "@/features/residence/api";
import { extractApiResponse } from "@/lib/api";

import { PageHeader } from "@/components/shared/PageHeader";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { Button } from "@/components/ui/button";

export default function TenantResidencePage() {
  const { data, isLoading } = useQuery({
    queryKey: ["tenant", "my-residence"],
    queryFn: () => residenceApi.myResidence().then(extractApiResponse<Declaration>),
  });
  const decl: Declaration | null = (data?.data as Declaration) ?? null;

  return (
    <div className="space-y-6 animate-fade-in">
      <PageHeader
        title="Tạm trú tạm vắng"
        description="Trạng thái đăng ký tạm trú của bạn và những người cùng thuê"
      />

      {isLoading && <Skeleton className="h-64 rounded-xl" />}

      {!isLoading && !decl && (
        <Card>
          <CardContent className="py-12 flex flex-col items-center gap-3 text-center">
            <HomeIcon className="h-10 w-10 text-muted-foreground/60" />
            <div>
              <p className="text-sm font-medium">Chưa có tờ khai CT01</p>
              <p className="text-xs text-muted-foreground mt-1 max-w-md">
                Chủ trọ chưa tạo tờ khai tạm trú cho phòng bạn. Vui lòng liên hệ để được hỗ trợ đăng ký.
              </p>
            </div>
          </CardContent>
        </Card>
      )}

      {decl && (
        <>
          <Card>
            <CardContent className="p-5 space-y-3">
              <div className="flex items-start justify-between">
                <div>
                  <p className="text-xs text-muted-foreground">Tờ khai #{decl.declaration_id}</p>
                  <p className="font-semibold text-lg">Phòng {decl.room_number}</p>
                </div>
                <Badge>{decl.status === "SUBMITTED" ? "Đã nộp" : "Đã xác nhận"}</Badge>
              </div>

              {decl.submitted_at && (
                <p className="text-xs text-muted-foreground">
                  Nộp: {new Date(decl.submitted_at).toLocaleString("vi-VN")}
                </p>
              )}
              {decl.expires_at && (
                <p className="text-xs text-muted-foreground">Hết hạn: {decl.expires_at}</p>
              )}

              {decl.ct01_pdf_path && (
                <a
                  href={`/api/v1/residence/declarations/${decl.declaration_id}/ct01.pdf`}
                  target="_blank"
                  rel="noreferrer"
                >
                  <Button variant="outline" className="mt-2">
                    <FileDown className="h-4 w-4 mr-2" /> Tải CT01 PDF
                  </Button>
                </a>
              )}
            </CardContent>
          </Card>

          <div>
            <h3 className="text-sm font-semibold mb-3 flex items-center gap-2">
              <Info className="h-4 w-4" /> Người trong tờ khai
            </h3>
            <div className="grid gap-3 sm:grid-cols-2">
              {decl.occupants.map((o) => (
                <Card key={o.occupant_id}>
                  <CardContent className="p-4 space-y-2">
                    <p className="font-semibold">{o.full_name}</p>
                    <p className="text-xs text-muted-foreground">
                      {o.gender || "—"} · {o.date_of_birth || "—"}
                    </p>
                    <div className="flex items-center gap-2 pt-2 border-t">
                      {o.already_registered_elsewhere ? (
                        <>
                          <CheckCircle2 className="h-4 w-4 text-green-600" />
                          <span className="text-[13px]">Đã đăng ký tạm trú</span>
                        </>
                      ) : (
                        <>
                          <XCircle className="h-4 w-4 text-amber-600" />
                          <span className="text-[13px]">Chưa đăng ký</span>
                        </>
                      )}
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
