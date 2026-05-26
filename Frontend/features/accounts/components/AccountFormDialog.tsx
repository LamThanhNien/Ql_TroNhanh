"use client";

import { useEffect } from "react";
import { useForm, useWatch, type Control, type FieldValues, type Path } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";

import type { LandlordProfileResponse } from "@/features/landlord-profile/types";
import type { AccountResponse } from "@/features/accounts/types";
import type { CccdQrData } from "@/lib/cccd-qr";

import { CccdQrScanner } from "@/components/shared/CccdQrScanner";
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  Form,
  FormControl,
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
import { Textarea } from "@/components/ui/textarea";

const ROLE_OPTIONS = [
  { value: "0", label: "Quản trị viên" },
  { value: "1", label: "Chủ trọ" },
  { value: "2", label: "Khách thuê" },
] as const;

const createSchema = z
  .object({
    username: z.string().min(3, "Tên đăng nhập tối thiểu 3 ký tự"),
    password: z.string().optional(),
    full_name: z.string().min(1, "Họ tên không được để trống"),
    role: z.string(),
    phone: z.string().optional(),
    email: z
      .string()
      .email("Email không hợp lệ")
      .optional()
      .or(z.literal("")),
    cccd: z.string().optional(),
    date_of_birth: z.string().optional(),
    gender: z.string().optional(),
    place_of_origin: z.string().optional(),
    permanent_address: z.string().optional(),
    tax_code: z.string().optional(),
    house_address: z.string().optional(),
  })
  .superRefine((data, ctx) => {
    if (data.role === "1" && !data.password?.trim()) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ["password"],
        message: "Chủ trọ cần có mật khẩu do quản trị viên nhập",
      });
    }
  });

const editSchema = z.object({
  full_name: z.string().min(1, "Họ tên không được để trống"),
  role: z.string(),
  phone: z.string().optional(),
  email: z
    .string()
    .email("Email không hợp lệ")
    .optional()
    .or(z.literal("")),
  cccd: z.string().optional(),
  date_of_birth: z.string().optional(),
  gender: z.string().optional(),
  place_of_origin: z.string().optional(),
  permanent_address: z.string().optional(),
});

export type CreateFormValues = z.infer<typeof createSchema>;
export type EditFormValues = z.infer<typeof editSchema>;

interface AccountFormDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  editingAccount: AccountResponse | null;
  landlordProfile?: LandlordProfileResponse | null;
  onSubmitCreate: (values: CreateFormValues) => void;
  onSubmitEdit: (values: EditFormValues) => void;
  isPending: boolean;
  isAdmin?: boolean;
}

function applyQrDataToCreateForm(
  form: ReturnType<typeof useForm<CreateFormValues>>,
  data: CccdQrData,
) {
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

function applyQrDataToEditForm(
  form: ReturnType<typeof useForm<EditFormValues>>,
  data: CccdQrData,
) {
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

function LandlordIdentityFields<TFieldValues extends FieldValues>({
  control,
  isLandlord = false,
}: {
  control: Control<TFieldValues>;
  isLandlord?: boolean;
}) {
  return (
    <div className="space-y-4 rounded-xl border bg-muted/20 p-4">
      <div className="space-y-1">
        <p className="text-sm font-semibold">
          {isLandlord ? "Thông tin CCCD chủ trọ" : "Thông tin định danh"}
        </p>
        <p className="text-sm text-muted-foreground">
          {isLandlord
            ? "Dữ liệu này sẽ được đồng bộ sang hồ sơ chủ trọ duy nhất của hệ thống."
            : "Thông tin CCCD và địa chỉ của tài khoản này."}
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <FormField
          control={control}
          name={"cccd" as Path<TFieldValues>}
          render={({ field }) => (
            <FormItem>
              <FormLabel className="text-[13px] font-semibold">Số CCCD</FormLabel>
              <FormControl>
                <Input placeholder="012345678901" {...field} className="rounded-xl h-12 text-[15px] border-2" />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />

        <FormField
          control={control}
          name={"date_of_birth" as Path<TFieldValues>}
          render={({ field }) => (
            <FormItem>
              <FormLabel className="text-[13px] font-semibold">Ngày sinh</FormLabel>
              <FormControl>
                <Input type="date" {...field} className="rounded-xl h-12 text-[15px] border-2" />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />

        <FormField
          control={control}
          name={"gender" as Path<TFieldValues>}
          render={({ field }) => (
            <FormItem>
              <FormLabel className="text-[13px] font-semibold">Giới tính</FormLabel>
              <FormControl>
                <Select key={field.value} defaultValue={field.value ?? ""} onValueChange={field.onChange}>
                  <SelectTrigger className="rounded-xl h-12 text-[15px]">
                    <SelectValue placeholder="Chọn giới tính" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="Nam">Nam</SelectItem>
                    <SelectItem value="Nữ">Nữ</SelectItem>
                  </SelectContent>
                </Select>
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />

        <FormField
          control={control}
          name={"place_of_origin" as Path<TFieldValues>}
          render={({ field }) => (
            <FormItem>
              <FormLabel className="text-[13px] font-semibold">Quê quán</FormLabel>
              <FormControl>
                <Input placeholder="Quê quán trên CCCD" {...field} className="rounded-xl h-12 text-[15px] border-2" />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />

        <FormField
          control={control}
          name={"permanent_address" as Path<TFieldValues>}
          render={({ field }) => (
            <FormItem className="md:col-span-2">
              <FormLabel className="text-[13px] font-semibold">Nơi thường trú</FormLabel>
              <FormControl>
                <Textarea
                  placeholder="Địa chỉ thường trú trên CCCD"
                  className="rounded-xl text-[15px] border-2 min-h-[96px]"
                  {...field}
                />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
      </div>
    </div>
  );
}

export function AccountFormDialog({
  open,
  onOpenChange,
  editingAccount,
  landlordProfile,
  onSubmitCreate,
  onSubmitEdit,
  isPending,
  isAdmin = false,
}: AccountFormDialogProps) {
  const isEditing = editingAccount !== null;
  const defaultCreateRole = isAdmin ? "1" : "2";

  const createForm = useForm<CreateFormValues>({
    resolver: zodResolver(createSchema),
    defaultValues: {
      username: "",
      password: "",
      full_name: "",
      role: defaultCreateRole,
      phone: "",
      email: "",
      cccd: "",
      date_of_birth: "",
      gender: "",
      place_of_origin: "",
      permanent_address: "",
      tax_code: "",
      house_address: "",
    },
  });

  const editForm = useForm<EditFormValues>({
    resolver: zodResolver(editSchema),
    defaultValues: {
      full_name: "",
      role: "2",
      phone: "",
      email: "",
      cccd: "",
      date_of_birth: "",
      gender: "",
      place_of_origin: "",
      permanent_address: "",
    },
  });

  const createRole = useWatch({ control: createForm.control, name: "role" });
  const editRole = useWatch({ control: editForm.control, name: "role" });
  const shouldShowCreateLandlordFields = createRole === "1";
  const shouldShowEditLandlordFields = editRole === "1";

  useEffect(() => {
    if (!open) return;

    if (isEditing && editingAccount) {
      editForm.reset({
        full_name: editingAccount.full_name,
        role: String(editingAccount.role),
        phone: editingAccount.phone ?? "",
        email: editingAccount.email ?? "",
        cccd: landlordProfile?.cccd ?? editingAccount.cccd ?? "",
        date_of_birth: (() => {
          const dob = landlordProfile?.date_of_birth ?? "";
          return dob.match(/^(\d{2})\/(\d{2})\/(\d{4})$/)
            ? dob.replace(/^(\d{2})\/(\d{2})\/(\d{4})$/, "$3-$2-$1")
            : dob;
        })(),
        gender: landlordProfile?.gender ?? "",
        place_of_origin: landlordProfile?.place_of_origin ?? "",
        permanent_address:
          landlordProfile?.permanent_address ??
          landlordProfile?.address ??
          editingAccount.permanent_address ??
          "",
      });
      return;
    }

    createForm.reset({
      username: "",
      password: "",
      full_name: "",
      role: defaultCreateRole,
      phone: "",
      email: "",
      cccd: "",
      date_of_birth: "",
      gender: "",
      place_of_origin: "",
      permanent_address: "",
      tax_code: "",
      house_address: "",
    });
  }, [open, isEditing, editingAccount, landlordProfile, createForm, editForm, defaultCreateRole]);

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="rounded-2xl max-h-[92vh] overflow-y-auto sm:max-w-[760px]">
        <DialogHeader>
          <DialogTitle>
            {isEditing
              ? `Chỉnh sửa tài khoản ${editingAccount?.username}`
              : "Thêm tài khoản mới"}
          </DialogTitle>
        </DialogHeader>

        {isEditing ? (
          <Form {...editForm}>
            <form
              onSubmit={editForm.handleSubmit(onSubmitEdit)}
              className="space-y-5"
            >
              {shouldShowEditLandlordFields ? (
                <CccdQrScanner
                  onApply={(data) => applyQrDataToEditForm(editForm, data)}
                  title="Quét CCCD chủ trọ"
                  description="Dùng camera hoặc ảnh CCCD để điền nhanh hồ sơ chủ trọ trước khi lưu."
                />
              ) : null}

              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                <FormField
                  control={editForm.control}
                  name="full_name"
                  render={({ field }) => (
                    <FormItem className="md:col-span-2">
                      <FormLabel className="text-[13px] font-semibold">Họ tên</FormLabel>
                      <FormControl>
                        <Input placeholder="Nguyễn Văn A" {...field} className="rounded-xl h-12 text-[15px] border-2" />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={editForm.control}
                  name="role"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel className="text-[13px] font-semibold">Vai trò</FormLabel>
                      <Select value={field.value} onValueChange={field.onChange}>
                        <FormControl>
                          <SelectTrigger className="rounded-xl h-12 text-[15px]">
                            <SelectValue placeholder="Chọn vai trò" />
                          </SelectTrigger>
                        </FormControl>
                        <SelectContent>
                          {ROLE_OPTIONS.map((option) => (
                            <SelectItem key={option.value} value={option.value}>
                              {option.label}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={editForm.control}
                  name="phone"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel className="text-[13px] font-semibold">Số điện thoại</FormLabel>
                      <FormControl>
                        <Input placeholder="0901234567" {...field} className="rounded-xl h-12 text-[15px] border-2" />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={editForm.control}
                  name="email"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel className="text-[13px] font-semibold">Email</FormLabel>
                      <FormControl>
                        <Input type="email" placeholder="owner@example.com" {...field} className="rounded-xl h-12 text-[15px] border-2" />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>

              {/* Always show identity fields in edit mode */}
              <LandlordIdentityFields control={editForm.control} isLandlord={shouldShowEditLandlordFields} />

              <DialogFooter>
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => onOpenChange(false)}
                  disabled={isPending}
                 className="rounded-xl h-11 text-[15px] font-semibold btn-press">
                  Hủy
                </Button>
                <Button type="submit" disabled={isPending} className="rounded-xl h-11 text-[15px] font-semibold btn-press">
                  {isPending ? "Đang lưu..." : "Lưu thay đổi"}
                </Button>
              </DialogFooter>
            </form>
          </Form>
        ) : (
          <Form {...createForm}>
            <form
              onSubmit={createForm.handleSubmit(onSubmitCreate)}
              className="space-y-5"
            >
              {shouldShowCreateLandlordFields ? (
                <CccdQrScanner
                  onApply={(data) => applyQrDataToCreateForm(createForm, data)}
                  title="Quét CCCD chủ trọ"
                  description="Đọc QR từ CCCD để điền nhanh thông tin cơ bản của chủ trọ trước khi tạo tài khoản."
                />
              ) : null}

              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                <FormField
                  control={createForm.control}
                  name="username"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel className="text-[13px] font-semibold">Tên đăng nhập</FormLabel>
                      <FormControl>
                        <Input placeholder="ten.dangnhap" {...field} className="rounded-xl h-12 text-[15px] border-2" />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={createForm.control}
                  name="password"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel className="text-[13px] font-semibold">Mật khẩu</FormLabel>
                      <FormControl>
                        <Input
                          type="password"
                          placeholder={
                            shouldShowCreateLandlordFields
                              ? "Nhập mật khẩu cho chủ trọ"
                              : "Để trống để dùng username"
                          }
                          {...field} className="rounded-xl h-12 text-[15px] border-2" />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={createForm.control}
                  name="full_name"
                  render={({ field }) => (
                    <FormItem className="md:col-span-2">
                      <FormLabel className="text-[13px] font-semibold">Họ tên</FormLabel>
                      <FormControl>
                        <Input placeholder="Nguyễn Văn A" {...field} className="rounded-xl h-12 text-[15px] border-2" />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                {isAdmin ? (
                  <div className="space-y-2">
                    <div className="text-[13px] font-semibold">Vai trò</div>
                    <Input
                      value="Chủ trọ"
                      readOnly
                      disabled
                      className="rounded-xl h-12 text-[15px] border-2"
                    />
                  </div>
                ) : (
                  <FormField
                    control={createForm.control}
                    name="role"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel className="text-[13px] font-semibold">Vai trò</FormLabel>
                        <Select value={field.value} onValueChange={field.onChange}>
                          <FormControl>
                            <SelectTrigger className="rounded-xl h-12 text-[15px]">
                              <SelectValue placeholder="Chọn vai trò" />
                            </SelectTrigger>
                          </FormControl>
                          <SelectContent>
                            {ROLE_OPTIONS.map((option) => (
                              <SelectItem key={option.value} value={option.value}>
                                {option.label}
                              </SelectItem>
                            ))}
                          </SelectContent>
                        </Select>
                        <FormMessage />
                      </FormItem>
                    )}
                  />
                )}

                <FormField
                  control={createForm.control}
                  name="phone"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel className="text-[13px] font-semibold">Số điện thoại</FormLabel>
                      <FormControl>
                        <Input placeholder="0901234567" {...field} className="rounded-xl h-12 text-[15px] border-2" />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={createForm.control}
                  name="email"
                  render={({ field }) => (
                    <FormItem className="md:col-span-2">
                      <FormLabel className="text-[13px] font-semibold">Email</FormLabel>
                      <FormControl>
                        <Input type="email" placeholder="owner@example.com" {...field} className="rounded-xl h-12 text-[15px] border-2" />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>

              {shouldShowCreateLandlordFields ? (
                <div className="rounded-xl border bg-primary/5 px-4 py-3 text-sm text-muted-foreground">
                  Tài khoản chủ trọ được quản trị viên nhập trực tiếp cả tên đăng nhập và mật khẩu, và sẽ không bị ép đổi mật khẩu ở lần đăng nhập đầu.
                </div>
              ) : (
                <div className="rounded-xl border bg-muted/30 px-4 py-3 text-sm text-muted-foreground">
                  Nếu để trống mật khẩu, hệ thống sẽ dùng tên đăng nhập làm mật khẩu mặc định. Với khách thuê, luồng chuẩn là tạo từ màn Khách thuê để hệ thống tự dùng số điện thoại cho đăng nhập.
                </div>
              )}

              {shouldShowCreateLandlordFields && isAdmin ? (
                <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                  <FormField
                    control={createForm.control}
                    name="tax_code"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel className="text-[13px] font-semibold">Mã số thuế (MST)</FormLabel>
                        <FormControl>
                          <Input placeholder="0123456789" {...field} className="rounded-xl h-12 text-[15px] border-2" />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />
                  <FormField
                    control={createForm.control}
                    name="house_address"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel className="text-[13px] font-semibold">Địa chỉ nhà trọ</FormLabel>
                        <FormControl>
                          <Input placeholder="123 Đường ABC, Quận 1" {...field} className="rounded-xl h-12 text-[15px] border-2" />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />
                </div>
              ) : null}

              {shouldShowCreateLandlordFields ? (
                <LandlordIdentityFields control={createForm.control} />
              ) : null}

              <DialogFooter>
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => onOpenChange(false)}
                  disabled={isPending}
                 className="rounded-xl h-11 text-[15px] font-semibold btn-press">
                  Hủy
                </Button>
                <Button type="submit" disabled={isPending} className="rounded-xl h-11 text-[15px] font-semibold btn-press">
                  {isPending ? "Đang tạo..." : "Tạo tài khoản"}
                </Button>
              </DialogFooter>
            </form>
          </Form>
        )}
      </DialogContent>
    </Dialog>
  );
}
