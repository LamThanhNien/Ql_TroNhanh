"use client";

import { useEffect } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";

import { Home, Receipt, MessageSquare, User, LogOut, Building2, Users, Home as HomeResidence, Bell } from "lucide-react";

import { useAuth } from "@/lib/auth";
import { useUnreadCount } from "@/features/notifications/hooks";
import { cn } from "@/lib/utils";
import { ThemeToggle } from "@/components/layout/ThemeToggle";
import { BottomTabBar } from "@/components/layout/BottomTabBar";
import { Skeleton } from "@/components/ui/skeleton";
import { Button } from "@/components/ui/button";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { ScrollArea } from "@/components/ui/scroll-area";

// ─── Nav items ────────────────────────────────────────────────────────────────

interface NavItem {
  label: string;
  href: string;
  icon: React.ElementType;
}

const navItems: NavItem[] = [
  { label: "Phòng của tôi", href: "/tenant", icon: Home },
  { label: "Hóa đơn", href: "/tenant/bills", icon: Receipt },
  { label: "Thông báo", href: "/tenant/notifications", icon: Bell },
  { label: "Người ở cùng", href: "/tenant/roommates", icon: Users },
  { label: "Tạm trú", href: "/tenant/residence", icon: HomeResidence },
  { label: "Yêu cầu", href: "/tenant/requests", icon: MessageSquare },
  { label: "Hồ sơ", href: "/tenant/profile", icon: User },
];

// ─── Tenant Sidebar ───────────────────────────────────────────────────────────

function TenantSidebar() {
  const pathname = usePathname();
  const { user } = useAuth();

  const initials = user?.full_name
    ?.split(" ")
    .map((n: string) => n[0])
    .slice(-2)
    .join("")
    .toUpperCase();

  return (
    <aside className="hidden sm:flex h-full flex-col sidebar-gradient w-16 lg:w-56 transition-all duration-200">
      {/* Logo */}
      <div className="flex h-16 items-center gap-3 px-4 lg:px-5">
        <div className="flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-xl bg-white/20">
          <Building2 className="h-5 w-5 text-white" />
        </div>
        <span className="hidden lg:block font-bold text-[15px] text-white truncate">
          Quản Lý Nhà Trọ
        </span>
      </div>

      {/* Nav */}
      <ScrollArea className="flex-1 px-2 lg:px-3 py-4">
        <nav className="space-y-1">
          {navItems.map((item) => {
            const active =
              item.href === "/tenant"
                ? pathname === "/tenant"
                : pathname.startsWith(item.href);
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                title={item.label}
                className={cn(
                  "group flex items-center gap-3 rounded-xl px-3 py-2.5 text-[14px] font-medium transition-colors duration-150 tap-target",
                  "justify-center lg:justify-start",
                  active
                    ? "bg-white/20 text-white shadow-sm"
                    : "text-white/70 hover:bg-white/10 hover:text-white"
                )}
              >
                <Icon className="h-5 w-5 flex-shrink-0" strokeWidth={active ? 2.5 : 2} />
                <span className="hidden lg:block flex-1">{item.label}</span>
              </Link>
            );
          })}
        </nav>
      </ScrollArea>

      {/* Footer */}
      {user && (
        <div className="border-t border-white/10 p-3 lg:p-4">
          <div className="flex items-center gap-3 justify-center lg:justify-start">
            <Avatar className="h-9 w-9 border-2 border-white/20 flex-shrink-0">
              <AvatarFallback className="bg-white/20 text-white text-xs font-semibold">
                {initials}
              </AvatarFallback>
            </Avatar>
            <div className="hidden lg:block min-w-0">
              <p className="truncate text-[13px] font-semibold text-white">{user.full_name}</p>
              <p className="truncate text-[11px] text-white/50">Khách thuê</p>
            </div>
          </div>
        </div>
      )}
    </aside>
  );
}

// ─── Tenant Topbar ────────────────────────────────────────────────────────────

function TenantTopbar() {
  const { user, logout } = useAuth();
  const router = useRouter();
  const { data: unreadCount } = useUnreadCount();

  const handleLogout = async () => {
    await logout();
    router.push("/login");
  };

  const initials = user?.full_name
    ?.split(" ")
    .map((n: string) => n[0])
    .slice(-2)
    .join("")
    .toUpperCase();

  return (
    <header className="flex h-16 items-center justify-between border-b bg-card px-4 sm:px-6">
      {/* Mobile: show logo; Desktop: greeting */}
      <div className="sm:hidden flex items-center gap-2">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary/10">
          <Building2 className="h-4 w-4 text-primary" />
        </div>
        <span className="font-bold text-[15px]">Nhà Trọ</span>
      </div>
      <div className="hidden sm:block text-[15px] text-muted-foreground">
        Xin chào,{" "}
        <span className="font-semibold text-foreground">{user?.full_name}</span>
      </div>

      <div className="flex items-center gap-1 sm:gap-2">
        <ThemeToggle />

        <Link href="/tenant/notifications" className="hidden sm:inline-flex">
          <Button
            variant="ghost"
            size="icon"
            className="relative h-10 w-10 rounded-xl tap-target"
            title="Thông báo"
          >
            <Bell className="h-5 w-5" />
            {!!unreadCount && unreadCount > 0 ? (
              <span className="absolute -right-0.5 -top-0.5 flex h-5 min-w-5 items-center justify-center rounded-full bg-destructive px-1 text-[10px] font-bold text-destructive-foreground">
                {unreadCount > 99 ? "99+" : unreadCount}
              </span>
            ) : null}
          </Button>
        </Link>

        <Avatar className="h-9 w-9 sm:hidden">
          <AvatarFallback className="bg-primary/10 text-primary text-xs font-semibold">
            {initials}
          </AvatarFallback>
        </Avatar>

        <div className="hidden sm:flex items-center gap-2">
          <Avatar className="h-9 w-9">
            <AvatarFallback className="bg-primary/10 text-primary text-xs font-semibold">
              {initials}
            </AvatarFallback>
          </Avatar>

          <Button
            variant="ghost"
            size="icon"
            onClick={handleLogout}
            title="Đăng xuất"
            className="h-10 w-10 rounded-xl tap-target"
          >
            <LogOut className="h-5 w-5" />
          </Button>
        </div>
      </div>
    </header>
  );
}

// ─── Layout ───────────────────────────────────────────────────────────────────

export default function TenantLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const { user, loading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!loading) {
      if (!user) {
        router.push("/login");
      } else if (user.role !== 2) {
        router.push("/dashboard");
      } else if (user.must_change_password) {
        router.push("/change-password");
      }
    }
  }, [user, loading, router]);

  if (loading) {
    return (
      <div className="flex h-screen items-center justify-center">
        <Skeleton className="h-12 w-48 rounded-xl" />
      </div>
    );
  }

  if (!user || user.role !== 2) return null;

  return (
    <div className="flex h-screen overflow-hidden bg-background">
      <TenantSidebar />
      <div className="flex flex-1 flex-col overflow-hidden">
        <TenantTopbar />
        <main className="flex-1 overflow-y-auto p-3 sm:p-4 lg:p-6 pb-20 sm:pb-6 animate-fade-in">
          {children}
        </main>
      </div>
      <BottomTabBar />
    </div>
  );
}
