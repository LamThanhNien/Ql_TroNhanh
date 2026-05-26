"use client";

import { useEffect } from "react";
import { usePathname, useRouter } from "next/navigation";
import { Sidebar } from "@/components/layout/Sidebar";
import { Topbar } from "@/components/layout/Topbar";
import { BottomTabBar } from "@/components/layout/BottomTabBar";
import { ImpersonateBanner } from "@/components/layout/ImpersonateBanner";
import { useAuth } from "@/lib/auth";
import { Skeleton } from "@/components/ui/skeleton";

const LANDLORD_ONLY_PATHS = [
  "/rooms", "/customers", "/contracts", "/services",
  "/utilities", "/bills", "/payments", "/requests",
  "/landlord-profile", "/residence", "/tax",
];

const ADMIN_ONLY_PATHS = ["/accounts", "/config", "/logs", "/iot"];

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const { user, loading, impersonate } = useAuth();
  const router = useRouter();
  const pathname = usePathname();

  const isForcedChangePassword = !!user?.must_change_password && pathname === "/change-password";

  useEffect(() => {
    if (!loading) {
      if (!user) {
        router.push("/login");
      } else if (user.role === 2 && !isForcedChangePassword) {
        router.push("/tenant");
      } else if (user.must_change_password && pathname !== "/change-password") {
        router.push("/change-password");
      } else if (user.role === 0 && !impersonate) {
        const isLandlordPage = LANDLORD_ONLY_PATHS.some(p => pathname.startsWith(p));
        if (isLandlordPage) router.push("/dashboard");
      } else if (user.role === 1) {
        const isAdminPage = ADMIN_ONLY_PATHS.some(p => pathname.startsWith(p));
        if (isAdminPage) router.push("/dashboard");
      }
    }
  }, [user, loading, router, pathname, isForcedChangePassword]);

  if (loading) {
    return (
      <div className="flex h-screen items-center justify-center">
        <Skeleton className="h-12 w-48 rounded-xl" />
      </div>
    );
  }

  if (!user || (user.role === 2 && !isForcedChangePassword)) return null;

  return (
    <div className="flex h-screen overflow-hidden bg-background">
      <Sidebar />
      <div className="flex flex-1 flex-col overflow-hidden">
        <ImpersonateBanner />
        <Topbar />
        <main className="flex-1 overflow-y-auto p-3 sm:p-4 lg:p-6 pb-20 sm:pb-6 animate-fade-in">
          {children}
        </main>
      </div>
      <BottomTabBar />
    </div>
  );
}
