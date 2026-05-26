"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { Skeleton } from "@/components/ui/skeleton";

export default function Home() {
  const { user, loading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!loading) {
      if (!user) router.replace("/login");
      else if (user.role === 2) router.replace("/tenant");
      else router.replace("/dashboard");
    }
  }, [user, loading, router]);

  return (
    <div className="flex h-screen items-center justify-center">
      <Skeleton className="h-12 w-48 rounded-xl" />
    </div>
  );
}
