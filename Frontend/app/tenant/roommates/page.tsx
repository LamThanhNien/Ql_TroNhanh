"use client";

import { useQuery } from "@tanstack/react-query";
import { Users, Phone, Cake, User as UserIcon } from "lucide-react";

import { tenantApi } from "@/features/tenant/api";
import { extractData } from "@/lib/api";

import { PageHeader } from "@/components/shared/PageHeader";
import { Card, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { Badge } from "@/components/ui/badge";

interface Roommate {
  customer_id: number;
  full_name: string;
  phone_masked: string | null;
  gender: string | null;
  birth_year: number | null;
}

interface RoommatesData {
  room_id: number;
  room_number: string;
  roommates: Roommate[];
}

function genderLabel(g: string | null): string {
  if (!g) return "—";
  const v = g.toLowerCase();
  if (v.startsWith("nam") || v === "m" || v === "male") return "Nam";
  if (v.startsWith("nữ") || v.startsWith("nu") || v === "f" || v === "female") return "Nữ";
  return g;
}

function initials(name: string): string {
  return name
    .split(" ")
    .map((n) => n[0])
    .slice(-2)
    .join("")
    .toUpperCase();
}

export default function TenantRoommatesPage() {
  const { data, isLoading, error } = useQuery({
    queryKey: ["tenant", "my-roommates"],
    queryFn: () => tenantApi.myRoommates().then(extractData<RoommatesData>),
  });

  const roommates = data?.roommates ?? [];

  return (
    <div className="space-y-6 animate-fade-in">
      <PageHeader
        title="Người ở cùng"
        description={
          data
            ? `Phòng ${data.room_number} · ${roommates.length} người cùng thuê`
            : "Danh sách những người đang thuê cùng phòng với bạn"
        }
      />

      {isLoading && (
        <div className="grid gap-3 sm:grid-cols-2">
          {[0, 1, 2].map((i) => (
            <Skeleton key={i} className="h-28 rounded-xl" />
          ))}
        </div>
      )}

      {error && (
        <Card>
          <CardContent className="py-10 text-center text-muted-foreground text-sm">
            Không thể tải danh sách người ở cùng. Vui lòng thử lại.
          </CardContent>
        </Card>
      )}

      {!isLoading && !error && roommates.length === 0 && (
        <Card>
          <CardContent className="py-12 flex flex-col items-center gap-3">
            <Users className="h-10 w-10 text-muted-foreground/60" />
            <p className="text-sm text-muted-foreground">
              Hiện chưa có ai khác thuê cùng phòng với bạn.
            </p>
          </CardContent>
        </Card>
      )}

      {!isLoading && roommates.length > 0 && (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {roommates.map((m) => (
            <Card key={m.customer_id} className="overflow-hidden">
              <CardContent className="p-4 space-y-3">
                <div className="flex items-center gap-3">
                  <div className="flex h-11 w-11 flex-shrink-0 items-center justify-center rounded-full bg-primary/10 text-primary font-semibold text-sm">
                    {initials(m.full_name)}
                  </div>
                  <div className="min-w-0 flex-1">
                    <p className="font-semibold text-[15px] truncate">{m.full_name}</p>
                    <Badge variant="secondary" className="mt-1 text-[11px]">
                      <UserIcon className="h-3 w-3 mr-1" />
                      {genderLabel(m.gender)}
                    </Badge>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-2 pt-2 border-t text-[13px]">
                  <div className="flex items-center gap-1.5 text-muted-foreground">
                    <Phone className="h-3.5 w-3.5" />
                    <span className="truncate">{m.phone_masked ?? "—"}</span>
                  </div>
                  <div className="flex items-center gap-1.5 text-muted-foreground">
                    <Cake className="h-3.5 w-3.5" />
                    <span>{m.birth_year ?? "—"}</span>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
