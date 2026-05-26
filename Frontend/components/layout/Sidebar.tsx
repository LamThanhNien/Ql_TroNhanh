"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard,
  BedDouble,
  Users,
  FileText,
  Settings2,
  Zap,
  Receipt,
  MessageSquare,
  Bell,
  UserCog,
  Settings,
  Building2,
  UserCircle,
  CreditCard,
  Cpu,
  Calculator,
} from "lucide-react";
import { cn, getRoleName } from "@/lib/utils";
import { useAuth } from "@/lib/auth";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";

interface NavItem {
  label: string;
  href: string;
  icon: React.ElementType;
}

const ADMIN_NAV: NavItem[] = [
  { label: "Tổng quan", href: "/dashboard", icon: LayoutDashboard },
  { label: "Tài khoản", href: "/accounts", icon: UserCog },
  { label: "Cài đặt", href: "/config", icon: Settings },
  { label: "IoT Thiết bị", href: "/iot", icon: Cpu },
  { label: "Nhật ký", href: "/logs", icon: FileText },
  { label: "Thông báo", href: "/notifications", icon: Bell },
];

const LANDLORD_NAV: NavItem[] = [
  { label: "Tổng quan", href: "/dashboard", icon: LayoutDashboard },
  { label: "Phòng trọ", href: "/rooms", icon: BedDouble },
  { label: "Khách thuê", href: "/customers", icon: Users },
  { label: "Hợp đồng", href: "/contracts", icon: FileText },
  { label: "Dịch vụ", href: "/services", icon: Settings2 },
  { label: "Điện nước", href: "/utilities", icon: Zap },
  { label: "Hóa đơn", href: "/bills", icon: Receipt },
  { label: "Thanh toán", href: "/payments", icon: CreditCard },
  { label: "Thuế 2026", href: "/tax", icon: Calculator },
  { label: "Yêu cầu", href: "/requests", icon: MessageSquare },
  { label: "Thông báo", href: "/notifications", icon: Bell },
  { label: "Hồ sơ chủ trọ", href: "/landlord-profile", icon: UserCircle },
];

interface SidebarProps {
  className?: string;
}

export function Sidebar({ className }: SidebarProps) {
  const pathname = usePathname();
  const { user, isAdmin, impersonate } = useAuth();

  // Admin in support mode (impersonate) sees the landlord's nav so the admin
  // can actually navigate landlord pages and help with setup. Backend keeps
  // the admin role + audit trail.
  const supportMode = isAdmin() && impersonate !== null;
  const navItems = isAdmin() && !supportMode ? ADMIN_NAV : LANDLORD_NAV;

  const initials = user?.full_name
    ?.split(" ")
    .map((n: string) => n[0])
    .slice(-2)
    .join("")
    .toUpperCase();

  return (
    <aside
      className={cn(
        "hidden sm:flex h-full flex-col sidebar-gradient",
        "w-16 lg:w-64 transition-all duration-200",
        className
      )}
    >
      {/* Logo */}
      <div className="flex h-16 items-center gap-3 px-4 lg:px-5">
        <div className="flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-xl bg-white/20">
          <Building2 className="h-5 w-5 text-white" />
        </div>
        <span className="hidden lg:block text-[15px] font-bold text-white truncate">
          Quản Lý Nhà Trọ
        </span>
      </div>

      {/* Section label — desktop only */}
      <div className="hidden lg:block px-5 pb-1 pt-4">
        <span className="text-[11px] font-semibold uppercase tracking-widest text-white/40">
          {supportMode ? "Hỗ trợ chủ trọ" : isAdmin() ? "Quản trị" : "Quản lý"}
        </span>
      </div>

      {/* Navigation */}
      <ScrollArea className="flex-1 px-2 lg:px-3 py-2">
        <nav className="space-y-1">
          {navItems.map((item) => {
            const active =
              item.href === "/dashboard"
                ? pathname === "/dashboard"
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

      {/* User footer */}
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
              <p className="truncate text-[11px] text-white/50">
                {getRoleName(user.role)}
              </p>
            </div>
          </div>
        </div>
      )}
    </aside>
  );
}
