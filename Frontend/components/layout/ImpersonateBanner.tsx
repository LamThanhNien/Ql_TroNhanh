"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { adminApi } from "@/features/admin/api";

export function ImpersonateBanner() {
  const { impersonate, exitImpersonate } = useAuth();
  const router = useRouter();
  const [landlordName, setLandlordName] = useState<string>("");

  useEffect(() => {
    if (!impersonate) {
      setLandlordName("");
      return;
    }
    // Fetch landlord display name once (best-effort).
    adminApi
      .getLandlord(impersonate.landlordId)
      .then((res) => {
        const data = res.data as unknown as { full_name: string; username: string };
        setLandlordName(`${data.full_name} (${data.username})`);
      })
      .catch(() => setLandlordName(`#${impersonate.landlordId}`));
  }, [impersonate]);

  if (!impersonate) return null;

  const onExit = async () => {
    await exitImpersonate();
    router.push("/accounts");
  };

  return (
    <div
      role="alert"
      className="sticky top-0 z-50 flex items-center gap-3 border-b-2 border-amber-600 bg-gradient-to-r from-amber-200 to-amber-300 px-4 py-2 text-sm text-amber-950 shadow-md"
    >
      <span className="text-base">🛠</span>
      <span>
        Chế độ hỗ trợ — bạn vẫn là <strong>admin</strong> nhưng đang xem &amp;
        thao tác trên dữ liệu của{" "}
        <strong>{landlordName || `chủ trọ #${impersonate.landlordId}`}</strong>
        . Mọi thay đổi được audit với actor = admin.
      </span>
      <button
        onClick={onExit}
        className="ml-auto rounded bg-amber-900 px-3 py-1 text-xs font-semibold text-white hover:bg-amber-800"
      >
        Thoát hỗ trợ
      </button>
    </div>
  );
}
