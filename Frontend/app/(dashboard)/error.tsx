"use client";

import { useEffect } from "react";
import { AlertTriangle } from "lucide-react";
import { Button } from "@/components/ui/button";

export default function DashboardError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    console.error("Dashboard route error:", error);
  }, [error]);

  return (
    <div
      role="alert"
      className="flex min-h-[60vh] flex-col items-center justify-center rounded-2xl border border-dashed border-destructive/40 bg-destructive/5 p-8 text-center animate-fade-in"
    >
      <AlertTriangle className="mb-3 h-10 w-10 text-destructive" aria-hidden />
      <h2 className="text-lg font-semibold text-foreground">
        Đã có lỗi xảy ra
      </h2>
      <p className="mt-1 max-w-md text-sm text-muted-foreground">
        {error.message || "Vui lòng thử lại sau ít phút."}
      </p>
      <Button variant="outline" size="sm" className="mt-4" onClick={reset}>
        Thử lại
      </Button>
    </div>
  );
}
