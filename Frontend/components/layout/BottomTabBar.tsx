"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard,
  Home,
  BedDouble,
  Receipt,
  Bell,
  Menu,
  Users,
  Settings,
  FileText,
  Wrench,
  CreditCard,
  MessageSquare,
  UserCircle,
  Settings2,
  Zap,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { useAuth } from "@/lib/auth";
import { MobileSheet } from "./MobileSheet";

interface TabItem {
  label: string;
  href: string;
  icon: React.ElementType;
}

interface MoreItem {
  label: string;
  href: string;
  icon: React.ElementType;
}

type Role = "admin" | "landlord" | "tenant";

const LANDLORD_TABS: TabItem[] = [
  { label: "Tổng quan", href: "/dashboard", icon: LayoutDashboard },
  { label: "Phòng", href: "/rooms", icon: BedDouble },
  { label: "Hóa đơn", href: "/bills", icon: Receipt },
  { label: "Thông báo", href: "/notifications", icon: Bell },
];

const LANDLORD_MORE: MoreItem[] = [
  { label: "Khách thuê", href: "/customers", icon: Users },
  { label: "Hợp đồng", href: "/contracts", icon: FileText },
  { label: "Dịch vụ", href: "/services", icon: Settings2 },
  { label: "Điện nước", href: "/utilities", icon: Zap },
  { label: "Thanh toán", href: "/payments", icon: CreditCard },
  { label: "Yêu cầu", href: "/requests", icon: MessageSquare },
  { label: "Hồ sơ chủ trọ", href: "/landlord-profile", icon: UserCircle },
];

const TENANT_TABS: TabItem[] = [
  { label: "Phòng", href: "/tenant", icon: Home },
  { label: "Hóa đơn", href: "/tenant/bills", icon: Receipt },
  { label: "Thông báo", href: "/tenant/notifications", icon: Bell },
  { label: "Yêu cầu", href: "/tenant/requests", icon: Wrench },
];

const TENANT_MORE: MoreItem[] = [
  { label: "Hợp đồng", href: "/tenant/contracts", icon: FileText },
  { label: "Người ở cùng", href: "/tenant/roommates", icon: Users },
  { label: "Hồ sơ", href: "/tenant/profile", icon: UserCircle },
];

const ADMIN_TABS: TabItem[] = [
  { label: "Tổng quan", href: "/dashboard", icon: LayoutDashboard },
  { label: "Tài khoản", href: "/accounts", icon: Users },
  { label: "Cài đặt", href: "/config", icon: Settings },
  { label: "Nhật ký", href: "/logs", icon: FileText },
  { label: "Thông báo", href: "/notifications", icon: Bell },
];

const ADMIN_MORE: MoreItem[] = [];

function getTabsAndMore(role: Role) {
  switch (role) {
    case "admin":
      return { tabs: ADMIN_TABS, more: ADMIN_MORE };
    case "tenant":
      return { tabs: TENANT_TABS, more: TENANT_MORE };
    default:
      return { tabs: LANDLORD_TABS, more: LANDLORD_MORE };
  }
}

function deriveRole(roleCode: number | undefined): Role {
  if (roleCode === 0) return "admin";
  if (roleCode === 2) return "tenant";
  return "landlord";
}

export function BottomTabBar() {
  const pathname = usePathname();
  const [moreOpen, setMoreOpen] = useState(false);
  const { user } = useAuth();
  const role = deriveRole(user?.role);
  const { tabs, more } = getTabsAndMore(role);

  const isActive = (href: string) => {
    if (href === "/dashboard" || href === "/tenant") return pathname === href;
    return pathname.startsWith(href);
  };

  const isMoreActive = more.some((item) => pathname.startsWith(item.href));

  return (
    <>
      <nav className="fixed bottom-0 left-0 right-0 z-50 flex h-16 items-center justify-around border-t bg-card/95 backdrop-blur-md sm:hidden">
        {tabs.map((tab) => {
          const active = isActive(tab.href);
          const Icon = tab.icon;
          return (
            <Link
              key={tab.href}
              href={tab.href}
              className={cn(
                "flex flex-col items-center justify-center gap-0.5 px-2 py-1 tap-target",
                active ? "text-primary" : "text-muted-foreground"
              )}
            >
              <div
                className={cn(
                  "flex h-8 w-8 items-center justify-center rounded-xl transition-colors",
                  active && "bg-primary/10"
                )}
              >
                <Icon className="h-5 w-5" strokeWidth={active ? 2.5 : 2} />
              </div>
              <span className="text-[11px] font-medium leading-none">{tab.label}</span>
            </Link>
          );
        })}
        {more.length > 0 && (
          <button
            onClick={() => setMoreOpen(true)}
            className={cn(
              "flex flex-col items-center justify-center gap-0.5 px-2 py-1 tap-target",
              isMoreActive ? "text-primary" : "text-muted-foreground"
            )}
          >
            <div
              className={cn(
                "flex h-8 w-8 items-center justify-center rounded-xl transition-colors",
                isMoreActive && "bg-primary/10"
              )}
            >
              <Menu className="h-5 w-5" strokeWidth={isMoreActive ? 2.5 : 2} />
            </div>
            <span className="text-[11px] font-medium leading-none">Thêm</span>
          </button>
        )}
      </nav>

      {more.length > 0 && (
        <MobileSheet
          open={moreOpen}
          onClose={() => setMoreOpen(false)}
          items={more}
        />
      )}
    </>
  );
}
