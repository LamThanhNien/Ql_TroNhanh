"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { toast } from "sonner";
import { useEffect } from "react";
import { User, KeyRound, Edit } from "lucide-react";

import { tenantApi } from "@/features/tenant/api";
import { authApi } from "@/features/auth/api";
import { extractData } from "@/lib/api";
import { getRoleName } from "@/lib/utils";
import { useAuth } from "@/lib/auth";
import type { AccountResponse } from "@/types";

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
import { Skeleton } from "@/components/ui/skeleton";

// ─── Zod schema: profile update ───────────────────────────────────────────────

const profileUpdateSchema = z.object({
  full_name: z.string().min(1, "Họ tên không được để trống"),
  phone: z.string().optional(),
  email: z.string().email("Email không hợp lệ").optional().or(z.literal("")),
});
type ProfileUpdateValues = z.infer<typeof profileUpdateSchema>;

// ─── Zod schema: change password ──────────────────────────────────────────────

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

// ─── Profile card skeleton ─────────────────────────────────────────────────────

function ProfileSkeleton() {
  return (
    <Card>
      <CardHeader>
        <div className="flex items-center gap-3">
          <Skeleton className="h-12 w-12 rounded-full" />
          <div className="space-y-2">
            <Skeleton className="h-5 w-40" />
            <Skeleton className="h-4 w-28" />
          </div>
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid grid-cols-2 gap-4">
          {[1, 2, 3, 4, 5].map((i) => (
            <div key={i} className="space-y-1">
              <Skeleton className="h-3 w-20" />
              <Skeleton className="h-4 w-32" />
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}

// ─── Main page ────────────────────────────────────────────────────────────────

export default function TenantProfilePage() {
  const { user } = useAuth();
  const qc = useQueryClient();

  // ── Query: load profile ────────────────────────────────────────────────────
  const { data: profile, isLoading } = useQuery({
    queryKey: ["tenant", "my-profile"],
    queryFn: () => tenantApi.myProfile().then(extractData<AccountResponse>),
  });

  const resolvedRole =
    typeof profile?.role === "number"
      ? profile.role
      : typeof user?.role === "number"
      ? user.role
      : 2;

  // ── Profile edit form ──────────────────────────────────────────────────────
  const profileEditForm = useForm<ProfileUpdateValues>({
    resolver: zodResolver(profileUpdateSchema),
    defaultValues: {
      full_name: "",
      phone: "",
      email: "",
    },
  });

  useEffect(() => {
    if (profile) {
      profileEditForm.reset({
        full_name: profile.full_name ?? "",
        phone: profile.phone ?? "",
        email: profile.email ?? "",
      });
    }
  }, [profile, profileEditForm]);

  const updateProfileMutation = useMutation({
    mutationFn: (data: ProfileUpdateValues) => tenantApi.updateProfile(data),
    onSuccess: () => {
      toast.success("Cập nhật thông tin thành công");
      qc.invalidateQueries({ queryKey: ["tenant", "my-profile"] });
    },
    onError: (err: Error) => toast.error(err.message ?? "Cập nhật thất bại"),
  });

  // ── Change password form ───────────────────────────────────────────────────
  const form = useForm<ChangePasswordFormValues>({
    resolver: zodResolver(changePasswordSchema),
    defaultValues: {
      old_password: "",
      new_password: "",
      confirm_new_password: "",
    },
  });

  // ── Mutation ──────────────────────────────────────────────────────────────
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

  const handleChangePassword = (values: ChangePasswordFormValues) => {
    changePasswordMutation.mutate({
      old_password: values.old_password,
      new_password: values.new_password,
    });
  };

  // ── Render ────────────────────────────────────────────────────────────────
  return (
    <div className="space-y-6 max-w-2xl animate-fade-in">
      <PageHeader
        title="Hồ sơ của tôi"
        description="Xem thông tin cá nhân và quản lý bảo mật tài khoản"
      />

      {/* Profile info card */}
      {isLoading ? (
        <ProfileSkeleton />
      ) : profile ? (
        <Card className="rounded-2xl">
          <CardHeader>
            <div className="flex items-center gap-3">
              <div className="flex h-12 w-12 items-center justify-center rounded-full bg-primary/10">
                <User className="h-6 w-6 text-primary" />
              </div>
              <div>
                <CardTitle className="text-lg">{profile.full_name}</CardTitle>
                <CardDescription>@{profile.username}</CardDescription>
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
                  <p className="text-sm font-medium">{profile.full_name}</p>
                </div>

                {/* Username */}
                <div>
                  <p className="text-xs font-medium text-muted-foreground uppercase tracking-wide mb-1">
                    Tên đăng nhập
                  </p>
                  <p className="text-sm font-medium">{profile.username}</p>
                </div>

                {/* Role */}
                <div>
                  <p className="text-xs font-medium text-muted-foreground uppercase tracking-wide mb-1">
                    Vai trò
                  </p>
                  <Badge
                    className={`font-medium border-0 ${
                      roleBadgeClass[resolvedRole] ?? ""
                    }`}
                  >
                    {getRoleName(resolvedRole)}
                  </Badge>
                </div>

                {/* Email */}
                <div>
                  <p className="text-xs font-medium text-muted-foreground uppercase tracking-wide mb-1">
                    Email
                  </p>
                  <p className="text-sm">
                    {profile.email ?? (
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
                    {profile.phone ?? (
                      <span className="text-muted-foreground">Chưa cập nhật</span>
                    )}
                  </p>
                </div>

                {/* CCCD */}
                {profile.cccd && (
                  <div>
                    <p className="text-xs font-medium text-muted-foreground uppercase tracking-wide mb-1">
                      CCCD
                    </p>
                    <p className="text-sm font-medium">{profile.cccd}</p>
                  </div>
                )}
              </div>

              <Separator />
            </div>
          </CardContent>
        </Card>
      ) : null}

      {/* Edit profile card */}
      <Card className="rounded-2xl">
        <CardHeader>
          <div className="flex items-center gap-2">
            <Edit className="h-5 w-5 text-muted-foreground" />
            <div>
              <CardTitle className="text-base">Chỉnh sửa thông tin</CardTitle>
              <CardDescription>Cập nhật họ tên, số điện thoại và email của bạn</CardDescription>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          <Form {...profileEditForm}>
            <form
              onSubmit={profileEditForm.handleSubmit((data) => updateProfileMutation.mutate(data))}
              className="space-y-4"
            >
              <FormField
                control={profileEditForm.control}
                name="full_name"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>
                      Họ tên <span className="text-destructive">*</span>
                    </FormLabel>
                    <FormControl>
                      <Input
                        className="rounded-xl h-11 text-[15px]"
                        placeholder="Nhập họ tên"
                        {...field}
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={profileEditForm.control}
                name="phone"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Số điện thoại</FormLabel>
                    <FormControl>
                      <Input
                        className="rounded-xl h-11 text-[15px]"
                        placeholder="Nhập số điện thoại"
                        {...field}
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={profileEditForm.control}
                name="email"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Email</FormLabel>
                    <FormControl>
                      <Input
                        className="rounded-xl h-11 text-[15px]"
                        type="email"
                        placeholder="Nhập email"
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
                  disabled={updateProfileMutation.isPending}
                >
                  {updateProfileMutation.isPending ? "Đang lưu..." : "Lưu thay đổi"}
                </Button>
              </div>
            </form>
          </Form>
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
                      Mật khẩu hiện tại{" "}
                      <span className="text-destructive">*</span>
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
                      Mật khẩu mới{" "}
                      <span className="text-destructive">*</span>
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
                      Xác nhận mật khẩu mới{" "}
                      <span className="text-destructive">*</span>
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
