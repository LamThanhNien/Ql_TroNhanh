"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { Bell, LogOut, User, KeyRound } from "lucide-react";

import { useAuth } from "@/lib/auth";
import { useUnreadCount } from "@/features/notifications/hooks";
import { ThemeToggle } from "./ThemeToggle";
import { Button } from "@/components/ui/button";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";

export function Topbar() {
  const { user, logout } = useAuth();
  const router = useRouter();
  const { data: unreadCount } = useUnreadCount();

  const handleLogout = async () => {
    await logout();
    router.push("/login");
  };

  const initials = user?.full_name
    .split(" ")
    .map((n) => n[0])
    .slice(-2)
    .join("")
    .toUpperCase();

  return (
    <header className="flex h-16 sm:h-16 items-center justify-between border-b bg-card px-4 sm:px-6">
      {/* Left: greeting */}
      <div className="text-[15px] text-muted-foreground">
        Xin chào,{" "}
        <span className="font-semibold text-foreground">{user?.full_name}</span>
      </div>

      {/* Right: actions */}
      <div className="flex items-center gap-1 sm:gap-2">
        <ThemeToggle />

        <Link href="/notifications" className="hidden sm:inline-flex">
          <Button
            variant="ghost"
            size="icon"
            className="relative h-10 w-10 rounded-xl tap-target"
          >
            <Bell className="h-5 w-5" />
            {!!unreadCount && unreadCount > 0 ? (
              <span className="absolute -right-0.5 -top-0.5 flex h-5 min-w-5 items-center justify-center rounded-full bg-destructive px-1 text-[10px] font-bold text-destructive-foreground">
                {unreadCount > 99 ? "99+" : unreadCount}
              </span>
            ) : null}
          </Button>
        </Link>

        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" className="relative h-10 w-10 rounded-full tap-target">
              <Avatar className="h-9 w-9">
                <AvatarFallback className="bg-primary/10 text-primary text-sm font-semibold">
                  {initials}
                </AvatarFallback>
              </Avatar>
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" className="w-56 rounded-xl">
            <DropdownMenuLabel>
              <div>
                <p className="font-semibold text-[15px]">{user?.full_name}</p>
                <p className="text-[13px] text-muted-foreground">{user?.username}</p>
              </div>
            </DropdownMenuLabel>
            <DropdownMenuSeparator />
            <DropdownMenuItem asChild className="rounded-lg tap-target">
              <Link href="/profile">
                <User className="mr-2 h-4 w-4" />
                Hồ sơ
              </Link>
            </DropdownMenuItem>
            <DropdownMenuItem asChild className="rounded-lg tap-target">
              <Link href="/change-password">
                <KeyRound className="mr-2 h-4 w-4" />
                Đổi mật khẩu
              </Link>
            </DropdownMenuItem>
            <DropdownMenuSeparator />
            <DropdownMenuItem onClick={handleLogout} className="text-destructive rounded-lg tap-target">
              <LogOut className="mr-2 h-4 w-4" />
              Đăng xuất
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
    </header>
  );
}
