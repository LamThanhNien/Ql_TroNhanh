"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { adminApi } from "@/features/admin/api";
import { extractData } from "@/lib/api";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";

interface AuditRow {
  log_id: number;
  landlord_account_id: number | null;
  actor_id: number | null;
  actor_username: string | null;
  actor_role: number | null;
  impersonated_landlord_id: number | null;
  action: string;
  target_type: string | null;
  target_id: number | null;
  description: string | null;
  ip_address: string | null;
  created_date: string | null;
}

export default function AdminAuditPage() {
  const { user } = useAuth();
  const router = useRouter();
  const [items, setItems] = useState<AuditRow[]>([]);
  const [action, setAction] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!user) return;
    if (user.role !== 0) {
      router.push("/dashboard");
      return;
    }
    adminApi
      .auditLog({ action: action || undefined })
      .then((r) => {
        setItems(extractData<{ items: AuditRow[] }>(r).items);
      })
      .finally(() => setLoading(false));
  }, [user, router, action]);

  if (loading) {
    return <Skeleton className="h-96 w-full" />;
  }

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-bold">Audit log</h1>
        <p className="text-sm text-muted-foreground">
          Mọi hành động, đặc biệt khi admin vào chế độ hỗ trợ chủ trọ.
        </p>
      </div>
      <Input
        placeholder="Lọc theo action (vd: ADMIN_IMPERSONATE_START)"
        value={action}
        onChange={(e) => setAction(e.target.value)}
        className="max-w-md"
      />
      <Card>
        <CardContent className="p-0">
          <table className="w-full text-sm">
            <thead className="bg-muted/40 text-xs uppercase text-muted-foreground">
              <tr>
                <th className="px-4 py-3 text-left">Thời gian</th>
                <th className="px-4 py-3 text-left">Actor</th>
                <th className="px-4 py-3 text-left">Landlord</th>
                <th className="px-4 py-3 text-left">Hành động</th>
                <th className="px-4 py-3 text-left">Mô tả</th>
              </tr>
            </thead>
            <tbody>
              {items.map((it) => (
                <tr key={it.log_id} className="border-t">
                  <td className="px-4 py-3 text-xs">
                    {it.created_date
                      ? new Date(it.created_date).toLocaleString("vi-VN")
                      : "-"}
                  </td>
                  <td className="px-4 py-3">
                    <div className="font-medium">{it.actor_username || "-"}</div>
                    {it.impersonated_landlord_id !== null && (
                      <div className="text-xs text-amber-700">
                        ← hỗ trợ chủ trọ #{it.impersonated_landlord_id}
                      </div>
                    )}
                  </td>
                  <td className="px-4 py-3 text-xs">
                    {it.landlord_account_id ?? "-"}
                  </td>
                  <td className="px-4 py-3 font-mono text-xs">{it.action}</td>
                  <td className="px-4 py-3 text-xs">{it.description || "-"}</td>
                </tr>
              ))}
              {items.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-4 py-8 text-center text-muted-foreground">
                    Không có log nào.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </CardContent>
      </Card>
    </div>
  );
}
