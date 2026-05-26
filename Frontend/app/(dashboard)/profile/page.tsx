"use client";

import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { useMutation } from "@tanstack/react-query";
import { toast } from "sonner";
import { KeyRound, User } from "lucide-react";

import { authApi } from "@/features/auth/api";
import { getRoleName } from "@/lib/utils";
import { useAuth } from "@/lib/auth";

import { PageHeader } from "@/components/shared/PageHeader";

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from "@/components/ui/form";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Separator } from "@/components/ui/separator";

// ─── Zod schema ────────────────────────────────────────────────────────────────

const changePasswordSchema = z
  .object({
    old_password: z.string().min(1, "Vui lòng nhập mật khẩu hiện tại"),
    new_password: z.string().min(6, "Mật khẩu mới tối thiểu 6 ký tự"),
    confirm_new_password: z.string().min(1, "Vui lòng xác nhận mật khẩu mới"),
  })
  .refine((data) => data.new_password === data.confirm_new_password, {
    message: "Mật khẩu xác nhận không khớp",
    path: ["confirm_new_password"],
  });

type ChangePasswordFormValues = z.infer<typeof changePasswordSchema>;

// ─── Role badge color ─────────────────────────────────────────────────────────

const roleBadgeClass: Record<number, string> = {
  0: "bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-200",
  1: "bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200",
  2: "bg-sky-100 text-sky-800 dark:bg-sky-900 dark:text-sky-200",
};

// ─── Main component ───────────────────────────────────────────────────────────

export default function ProfilePage() {
  const { user } = useAuth();

  // ── Change password form ──────────────────────────────────────────────────────
  const form = useForm<ChangePasswordFormValues>({
    resolver: zodResolver(changePasswordSchema),
    defaultValues: {
      old_password: "",
      new_password: "",
      confirm_new_password: "",
    },
  });

  // ── Mutation ──────────────────────────────────────────────────────────────────
  const changePasswordMutation = useMutation({
    mutationFn: (data: { old_password: string; new_password: string }) =>
      authApi.changePassword(data.old_password, data.new_password),
    onSuccess: () => {
      toast.success("Đổi mật khẩu thành công");
      form.reset();
    },
    onError: (err: Error) => {
      toast.error(err.message ?? "Đổi mật khẩu thất bại");
    },
  });

  // ── Handler ───────────────────────────────────────────────────────────────────
  const handleChangePassword = (values: ChangePasswordFormValues) => {
    changePasswordMutation.mutate({
      old_password: values.old_password,
      new_password: values.new_password,
    });
  };

  // ── Render ────────────────────────────────────────────────────────────────────
  return (
    <div className="space-y-6 max-w-2xl animate-fade-in">
      <PageHeader
        title="Hồ sơ cá nhân"
        description="Xem thông tin và quản lý bảo mật tài khoản của bạn"
      />

      {/* User info card */}
      <Card className="rounded-2xl">
        <CardHeader>
          <div className="flex items-center gap-3">
            <div className="flex h-12 w-12 items-center justify-center rounded-full bg-primary/10">
              <User className="h-6 w-6 text-primary" />
            </div>
            <div>
              <CardTitle className="text-lg">
                {user?.full_name ?? "—"}
              </CardTitle>
              <CardDescription>@{user?.username ?? "—"}</CardDescription>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              {/* Full name */}
              <div>
                <p className="text-xs font-medium text-muted-foreground uppercase tracking-wide mb-1">
                  Họ tên
                </p>
                <p className="text-sm font-medium">{user?.full_name ?? "—"}</p>
              </div>

              {/* Username */}
              <div>
                <p className="text-xs font-medium text-muted-foreground uppercase tracking-wide mb-1">
                  Tên đăng nhập
                </p>
                <p className="text-sm font-medium">{user?.username ?? "—"}</p>
              </div>

              {/* Role */}
              <div>
                <p className="text-xs font-medium text-muted-foreground uppercase tracking-wide mb-1">
                  Vai trò
                </p>
                {user != null ? (
                  <Badge
                    className={`font-medium border-0 ${
                      roleBadgeClass[user.role] ?? ""
                    }`}
                  >
                    {getRoleName(user.role)}
                  </Badge>
                ) : (
                  <span className="text-sm">—</span>
                )}
              </div>

              {/* Email */}
              <div>
                <p className="text-xs font-medium text-muted-foreground uppercase tracking-wide mb-1">
                  Email
                </p>
                <p className="text-sm">
                  {user?.email ? (
                    user.email
                  ) : (
                    <span className="text-muted-foreground">Chưa cập nhật</span>
                  )}
                </p>
              </div>

              {/* Phone */}
              <div>
                <p className="text-xs font-medium text-muted-foreground uppercase tracking-wide mb-1">
                  Số điện thoại
                </p>
                <p className="text-sm">
                  {user?.phone ? (
                    user.phone
                  ) : (
                    <span className="text-muted-foreground">Chưa cập nhật</span>
                  )}
                </p>
              </div>
            </div>

            <Separator />

            <p className="text-xs text-muted-foreground">
              Để cập nhật thông tin cá nhân, vui lòng liên hệ quản trị viên hệ thống.
            </p>
          </div>
        </CardContent>
      </Card>

      {/* Change password card */}
      <Card className="rounded-2xl">
        <CardHeader>
          <div className="flex items-center gap-2">
            <KeyRound className="h-5 w-5 text-muted-foreground" />
            <div>
              <CardTitle className="text-base">Đổi mật khẩu</CardTitle>
              <CardDescription>
                Cập nhật mật khẩu để bảo vệ tài khoản của bạn
              </CardDescription>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          <Form {...form}>
            <form
              onSubmit={form.handleSubmit(handleChangePassword)}
              className="space-y-4"
            >
              <FormField
                control={form.control}
                name="old_password"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>
                      Mật khẩu hiện tại <span className="text-destructive">*</span>
                    </FormLabel>
                    <FormControl>
                      <Input
                        className="rounded-xl h-11 text-[15px]"
                        type="password"
                        placeholder="Nhập mật khẩu hiện tại"
                        autoComplete="current-password"
                        {...field}
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="new_password"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>
                      Mật khẩu mới <span className="text-destructive">*</span>
                    </FormLabel>
                    <FormControl>
                      <Input
                        className="rounded-xl h-11 text-[15px]"
                        type="password"
                        placeholder="Tối thiểu 6 ký tự"
                        autoComplete="new-password"
                        {...field}
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="confirm_new_password"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>
                      Xác nhận mật khẩu mới <span className="text-destructive">*</span>
                    </FormLabel>
                    <FormControl>
                      <Input
                        className="rounded-xl h-11 text-[15px]"
                        type="password"
                        placeholder="Nhập lại mật khẩu mới"
                        autoComplete="new-password"
                        {...field}
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <div className="pt-2">
                <Button
                  type="submit"
                  className="rounded-xl h-11 text-[15px] font-semibold btn-press tap-target"
                  disabled={changePasswordMutation.isPending}
                >
                  {changePasswordMutation.isPending
                    ? "Đang xử lý..."
                    : "Đổi mật khẩu"}
                </Button>
              </div>
            </form>
          </Form>
        </CardContent>
      </Card>
    </div>
  );
}
