"use client";

import { useEffect } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Save, UserCircle } from "lucide-react";
import { toast } from "sonner";

import { useLandlordProfile, useUpdateLandlordProfile } from "@/features/landlord-profile/hooks";
import type { LandlordProfileUpdate } from "@/features/landlord-profile/types";
import type { CccdQrData } from "@/lib/cccd-qr";
import { PageHeader } from "@/components/shared/PageHeader";
import { CccdQrScanner } from "@/components/shared/CccdQrScanner";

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
  FormDescription,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from "@/components/ui/form";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { Textarea } from "@/components/ui/textarea";

const schema = z.object({
  full_name: z.string().optional(),
  cccd: z.string().optional(),
  cccd_issue_date: z.string().optional(),
  cccd_issue_place: z.string().optional(),
  date_of_birth: z.string().optional(),
  gender: z.string().optional(),
  place_of_origin: z.string().optional(),
  permanent_address: z.string().optional(),
  phone: z.string().optional(),
  email: z.string().email("Email không hợp lệ").optional().or(z.literal("")),
  house_address: z.string().optional(),
  tax_code: z.string().optional(),
  first_declaration_date: z.string().optional(),
  first_declaration_no: z.string().optional(),
});

type FormValues = z.infer<typeof schema>;

export default function LandlordProfilePage() {
  const { data: profile, isLoading } = useLandlordProfile();
  const updateMutation = useUpdateLandlordProfile();

  const form = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      full_name: "",
      cccd: "",
      cccd_issue_date: "",
      cccd_issue_place: "",
      date_of_birth: "",
      gender: "",
      place_of_origin: "",
      permanent_address: "",
      phone: "",
      email: "",
      house_address: "",
    },
  });

  useEffect(() => {
    if (!profile) return;
    // Convert DD/MM/YYYY → YYYY-MM-DD for the date input
    const dob = profile.date_of_birth ?? "";
    const dobForInput = dob.match(/^(\d{2})\/(\d{2})\/(\d{4})$/)
      ? dob.replace(/^(\d{2})\/(\d{2})\/(\d{4})$/, "$3-$2-$1")
      : dob;
    form.reset({
      full_name: profile.full_name ?? "",
      cccd: profile.cccd ?? "",
      cccd_issue_date: profile.cccd_issue_date ?? "",
      cccd_issue_place: profile.cccd_issue_place ?? "",
      date_of_birth: dobForInput,
      gender: profile.gender ?? "",
      place_of_origin: profile.place_of_origin ?? "",
      permanent_address: profile.permanent_address ?? profile.address ?? "",
      phone: profile.phone ?? "",
      email: profile.email ?? "",
      house_address: profile.house_address ?? "",
      tax_code: profile.tax_code ?? "",
      first_declaration_date: profile.first_declaration_date ?? "",
      first_declaration_no: profile.first_declaration_no ?? "",
    });
  }, [profile, form]);

  function applyQrData(data: CccdQrData) {
    if (data.cccd) form.setValue("cccd", data.cccd, { shouldDirty: true });
    if (data.full_name) form.setValue("full_name", data.full_name, { shouldDirty: true });
    if (data.date_of_birth) {
      form.setValue("date_of_birth", data.date_of_birth, { shouldDirty: true });
    }
    if (data.gender) form.setValue("gender", data.gender, { shouldDirty: true });
    if (data.place_of_origin) {
      form.setValue("place_of_origin", data.place_of_origin, { shouldDirty: true });
    }
    if (data.permanent_address) {
      form.setValue("permanent_address", data.permanent_address, { shouldDirty: true });
    }
  }

  function handleSubmit(values: FormValues) {
    const payload: LandlordProfileUpdate = {};
    Object.entries(values).forEach(([key, value]) => {
      if (value !== undefined) {
        payload[key as keyof LandlordProfileUpdate] = value;
      }
    });

    updateMutation.mutate(payload, {
      onSuccess: () => toast.success("Cập nhật hồ sơ chủ trọ thành công"),
      onError: (error: Error) =>
        toast.error(error.message || "Cập nhật hồ sơ chủ trọ thất bại"),
    });
  }

  if (isLoading) {
    return (
      <div className="space-y-6">
        <PageHeader title="Hồ sơ chủ trọ" />
        <div className="space-y-4">
          {Array.from({ length: 7 }).map((_, index) => (
            <Skeleton key={index} className="h-10 w-full" />
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6 animate-fade-in">
      <PageHeader
        title="Hồ sơ chủ trọ"
        description="Thông tin này được dùng trong hợp đồng thuê và đồng bộ với tài khoản chủ trọ duy nhất của hệ thống."
      />

      <Card className="rounded-2xl">
        <CardHeader className="flex flex-row items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-full bg-primary/10">
            <UserCircle className="h-5 w-5 text-primary" />
          </div>
          <div>
            <CardTitle>Thông tin pháp lý và vận hành</CardTitle>
            <CardDescription>
              Dùng cho Bên A trong hợp đồng và các luồng hiển thị thông tin chủ trọ.
            </CardDescription>
          </div>
        </CardHeader>
        <CardContent className="space-y-5">
          <CccdQrScanner
            onApply={applyQrData}
            title="Quét CCCD chủ trọ"
            description="Đọc nhanh các trường cơ bản từ QR CCCD rồi chỉnh tay lại nếu cần."
          />

          <Form {...form}>
            <form onSubmit={form.handleSubmit(handleSubmit)} className="space-y-5">
              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                <FormField
                  control={form.control}
                  name="full_name"
                  render={({ field }) => (
                    <FormItem className="md:col-span-2">
                      <FormLabel>Họ và tên</FormLabel>
                      <FormControl>
                        <Input placeholder="Nguyễn Văn A" className="rounded-xl h-11 text-[15px]" {...field} />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="cccd"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Số CCCD</FormLabel>
                      <FormControl>
                        <Input placeholder="079123456789" className="rounded-xl h-11 text-[15px]" {...field} />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="phone"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Số điện thoại</FormLabel>
                      <FormControl>
                        <Input placeholder="0901234567" className="rounded-xl h-11 text-[15px]" {...field} />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="date_of_birth"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Ngày sinh</FormLabel>
                      <FormControl>
                        <Input type="date" className="rounded-xl h-11 text-[15px]" {...field} />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="gender"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Giới tính</FormLabel>
                      <Select key={field.value} onValueChange={field.onChange} defaultValue={field.value}>
                        <FormControl>
                          <SelectTrigger className="rounded-xl h-11 text-[15px]">
                            <SelectValue placeholder="Chọn giới tính" />
                          </SelectTrigger>
                        </FormControl>
                        <SelectContent>
                          <SelectItem value="Nam">Nam</SelectItem>
                          <SelectItem value="Nữ">Nữ</SelectItem>
                        </SelectContent>
                      </Select>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="place_of_origin"
                  render={({ field }) => (
                    <FormItem className="md:col-span-2">
                      <FormLabel>Quê quán</FormLabel>
                      <FormControl>
                        <Input placeholder="Quê quán trên CCCD" className="rounded-xl h-11 text-[15px]" {...field} />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="permanent_address"
                  render={({ field }) => (
                    <FormItem className="md:col-span-2">
                      <FormLabel>Nơi thường trú</FormLabel>
                      <FormControl>
                        <Textarea
                          placeholder="Địa chỉ thường trú trên CCCD"
                          className="rounded-xl text-[15px] min-h-[96px]"
                          {...field}
                        />
                      </FormControl>
                      <FormDescription>
                        Đây là địa chỉ thường trú của chủ thể hợp đồng bên A.
                      </FormDescription>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="cccd_issue_date"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Ngày cấp CCCD</FormLabel>
                      <FormControl>
                        <Input placeholder="15/06/2020" className="rounded-xl h-11 text-[15px]" {...field} />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="cccd_issue_place"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Nơi cấp CCCD</FormLabel>
                      <FormControl>
                        <Input placeholder="CA TP.HCM" className="rounded-xl h-11 text-[15px]" {...field} />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="house_address"
                  render={({ field }) => (
                    <FormItem className="md:col-span-2">
                      <FormLabel>Địa chỉ nhà trọ</FormLabel>
                      <FormControl>
                        <Textarea
                          placeholder="Địa chỉ nhà cho thuê xuất hiện trong phần đầu hợp đồng"
                          className="rounded-xl text-[15px] min-h-[96px]"
                          {...field}
                        />
                      </FormControl>
                      <FormDescription>
                        Dùng trong phần mô tả địa điểm tài sản cho thuê ở hợp đồng.
                      </FormDescription>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="email"
                  render={({ field }) => (
                    <FormItem className="md:col-span-2">
                      <FormLabel>Email</FormLabel>
                      <FormControl>
                        <Input type="email" placeholder="landlord@example.com" className="rounded-xl h-11 text-[15px]" {...field} />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>

              {/* ── Thuế: tờ khai lần đầu ───────────────────────────────── */}
              <div className="rounded-xl border bg-muted/20 p-4 space-y-3">
                <div className="space-y-1">
                  <p className="text-sm font-semibold">Tờ khai thuế (01/CNKD) — lần đầu</p>
                  <p className="text-xs text-muted-foreground">
                    Sau khi cơ quan thuế cấp số tờ khai lần đầu, nhập 2 trường dưới đây.
                    Hệ thống sẽ tự động đánh dấu các tờ khai tiếp theo là <i>tờ khai tiếp theo</i> + tham chiếu về số/ngày này.
                  </p>
                </div>
                <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                  <FormField
                    control={form.control}
                    name="tax_code"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Mã số thuế (MST)</FormLabel>
                        <FormControl>
                          <Input placeholder="0123456789 (hoặc dùng CCCD)" className="rounded-xl h-11 text-[15px]" {...field} />
                        </FormControl>
                        <FormDescription>Cá nhân có thể dùng CCCD làm MST.</FormDescription>
                        <FormMessage />
                      </FormItem>
                    )}
                  />
                  <FormField
                    control={form.control}
                    name="first_declaration_no"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Số tờ khai lần đầu</FormLabel>
                        <FormControl>
                          <Input placeholder="VD: 0123/CNKD/2026" className="rounded-xl h-11 text-[15px]" {...field} />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />
                  <FormField
                    control={form.control}
                    name="first_declaration_date"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Ngày khai lần đầu</FormLabel>
                        <FormControl>
                          <Input type="date" className="rounded-xl h-11 text-[15px]" {...field} />
                        </FormControl>
                        <FormDescription>Ngày trên tờ khai gốc do CQT cấp.</FormDescription>
                        <FormMessage />
                      </FormItem>
                    )}
                  />
                </div>
              </div>

              <div className="pt-2">
                <Button type="submit" disabled={updateMutation.isPending} className="rounded-xl h-11 text-[15px] font-semibold btn-press tap-target">
                  <Save className="mr-2 h-4 w-4" />
                  {updateMutation.isPending ? "Đang lưu..." : "Lưu thông tin"}
                </Button>
              </div>
            </form>
          </Form>
        </CardContent>
      </Card>
    </div>
  );
}
