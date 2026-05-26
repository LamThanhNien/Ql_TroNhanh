"use client";

import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { toast } from "sonner";
import { Loader2, ShieldAlert } from "lucide-react";
import { useRouter } from "next/navigation";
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
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { authApi } from "@/features/auth/api";
import { useAuth } from "@/lib/auth";

const schema = z
  .object({
    old_password: z.string().min(1, "Nhập mật khẩu hiện tại"),
    new_password: z.string().min(6, "Mật khẩu mới ít nhất 6 ký tự"),
    confirm_password: z.string().min(1, "Xác nhận mật khẩu"),
  })
  .refine((d) => d.new_password === d.confirm_password, {
    message: "Mật khẩu xác nhận không khớp",
    path: ["confirm_password"],
  });

type FormValues = z.infer<typeof schema>;

export default function ChangePasswordPage() {
  const { user, clearMustChangePassword } = useAuth();
  const router = useRouter();
  const isForced = !!user?.must_change_password;

  const form = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { old_password: "", new_password: "", confirm_password: "" },
  });

  const onSubmit = async (values: FormValues) => {
    try {
      await authApi.changePassword(values.old_password, values.new_password);
      toast.success("Đổi mật khẩu thành công!");
      await clearMustChangePassword();
      form.reset();
      if (user?.role === 2) router.push("/tenant");
      else router.push("/dashboard");
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : "Đổi mật khẩu thất bại";
      toast.error(message);
    }
  };

  return (
    <div className="animate-fade-in">
      <PageHeader title="Đổi mật khẩu" />
      <div className="max-w-md space-y-4">
        {isForced && (
          <div className="flex items-start gap-3 rounded-lg border border-destructive/50 bg-destructive/10 p-4 text-sm text-destructive">
            <ShieldAlert className="h-4 w-4 mt-0.5 flex-shrink-0" />
            <span>Bạn phải đổi mật khẩu mặc định trước khi tiếp tục. Mật khẩu mặc định là <strong>tên đăng nhập</strong> của bạn.</span>
          </div>
        )}
        <Card className="rounded-2xl">
          <CardHeader>
            <CardTitle>Thay đổi mật khẩu</CardTitle>
            <CardDescription>Nhập mật khẩu hiện tại và mật khẩu mới</CardDescription>
          </CardHeader>
          <CardContent>
            <Form {...form}>
              <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
                <FormField
                  control={form.control}
                  name="old_password"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Mật khẩu hiện tại</FormLabel>
                      <FormControl>
                        <Input className="rounded-xl h-11 text-[15px]" type="password" {...field} />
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
                      <FormLabel>Mật khẩu mới</FormLabel>
                      <FormControl>
                        <Input className="rounded-xl h-11 text-[15px]" type="password" {...field} />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
                <FormField
                  control={form.control}
                  name="confirm_password"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Xác nhận mật khẩu mới</FormLabel>
                      <FormControl>
                        <Input className="rounded-xl h-11 text-[15px]" type="password" {...field} />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
                <Button
                  type="submit"
                  className="w-full rounded-xl h-11 text-[15px] font-semibold btn-press tap-target"
                  disabled={form.formState.isSubmitting}
                >
                  {form.formState.isSubmitting && (
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  )}
                  Đổi mật khẩu
                </Button>
              </form>
            </Form>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
