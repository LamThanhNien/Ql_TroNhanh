"use client";

import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { toast } from "sonner";
import { Save } from "lucide-react";

import {
  useConfig,
  useUpdateConfig,
  useLandlordConfig,
  useUpdateLandlordConfig,
} from "@/features/config/hooks";
import { useAuth } from "@/lib/auth";
import { adminApi, type LandlordSummary } from "@/features/admin/api";

import { PageHeader } from "@/components/shared/PageHeader";

import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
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
  FormDescription,
} from "@/components/ui/form";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from "@/components/ui/select";

// ─── Zod schemas (one per tab) ────────────────────────────────────────────────

const generalSchema = z.object({
  website_name: z.string().optional(),
  contact_phone: z.string().optional(),
  contact_email: z.string().email("Email không hợp lệ").optional().or(z.literal("")),
  address: z.string().optional(),
  logo_url: z.string().optional(),
});

const paymentSchema = z.object({
  payment_api_key: z.string().optional(),
  payment_secret_key: z.string().optional(),
  payment_return_url: z.string().optional(),
  momo_partner_code: z.string().optional(),
});

const bankSchema = z.object({
  bank_short_code: z.string().optional(),
  bank_account_number: z
    .string()
    .optional()
    .refine((v) => !v || /^\d+$/.test(v), {
      message: "Số tài khoản chỉ được chứa chữ số",
    }),
  bank_account_name: z
    .string()
    .optional()
    .refine((v) => !v || /^[A-Z0-9\s]+$/.test(v), {
      message: "Tên tài khoản phải viết IN HOA, không dấu (VD: NGUYEN VAN A)",
    }),
  sepay_webhook_token: z.string().optional(),
});

const taxSchema = z.object({
  tax_business_code: z.enum(["55203", "5520", "5590"]),
  tax_authority_name: z.string().optional(),
  tax_authority_code: z.string().optional(),
  tax_declaration_kind: z.enum(["FIRST", "SUPPLEMENT"]),
  tax_declaration_supplement_no: z.string().optional().refine(
    (v) => !v || /^\d+$/.test(v),
    { message: "Lần bổ sung phải là số nguyên" }
  ),
  tax_business_address: z.string().optional(),
  tax_business_district: z.string().optional(),
  tax_business_province: z.string().optional(),
  tax_threshold_vnd: z.string().optional().refine(
    (v) => !v || /^\d+$/.test(v),
    { message: "Ngưỡng phải là số nguyên VND" }
  ),
  tax_vat_rate: z.string().optional().refine(
    (v) => !v || (!Number.isNaN(Number(v)) && Number(v) >= 0 && Number(v) <= 1),
    { message: "Tỷ lệ VAT 0..1 (VD: 0.05)" }
  ),
  tax_pit_rate: z.string().optional().refine(
    (v) => !v || (!Number.isNaN(Number(v)) && Number(v) >= 0 && Number(v) <= 1),
    { message: "Tỷ lệ TNCN 0..1 (VD: 0.05)" }
  ),
  tax_law_reference: z.string().optional(),
});

type GeneralFormValues = z.infer<typeof generalSchema>;
type PaymentFormValues = z.infer<typeof paymentSchema>;
type BankFormValues = z.infer<typeof bankSchema>;
type TaxFormValues = z.infer<typeof taxSchema>;

// ─── Main component ───────────────────────────────────────────────────────────

export default function ConfigPage() {
  const { isAdmin, impersonate } = useAuth();
  const adminUnscoped = isAdmin() && !impersonate;

  const [landlords, setLandlords] = useState<LandlordSummary[]>([]);
  const [selectedLandlordId, setSelectedLandlordId] = useState<number | null>(
    null,
  );

  useEffect(() => {
    if (!adminUnscoped) return;
    adminApi
      .listLandlords({ page_size: 200 })
      .then((r) =>
        setLandlords(
          (r.data as unknown as { items: LandlordSummary[] }).items ?? [],
        ),
      )
      .catch(() => setLandlords([]));
  }, [adminUnscoped]);

  const ownConfig = useConfig();
  const landlordConfig = useLandlordConfig(adminUnscoped ? selectedLandlordId : null);

  const ownUpdate = useUpdateConfig();
  const landlordUpdate = useUpdateLandlordConfig(selectedLandlordId);

  const useLandlordSource = adminUnscoped && selectedLandlordId !== null;
  const config = useLandlordSource ? landlordConfig.data : ownConfig.data;
  const isLoading = useLandlordSource ? landlordConfig.isLoading : ownConfig.isLoading;
  const updateMutation = useLandlordSource ? landlordUpdate : ownUpdate;

  // ── General form ──────────────────────────────────────────────────────────────
  const generalForm = useForm<GeneralFormValues>({
    resolver: zodResolver(generalSchema),
    defaultValues: {
      website_name: "",
      contact_phone: "",
      contact_email: "",
      address: "",
      logo_url: "",
    },
  });

  // ── Payment form ──────────────────────────────────────────────────────────────
  const paymentForm = useForm<PaymentFormValues>({
    resolver: zodResolver(paymentSchema),
    defaultValues: {
      payment_api_key: "",
      payment_secret_key: "",
      payment_return_url: "",
      momo_partner_code: "",
    },
  });

  // ── Tax form ────────────────────────────────────────────────────────────────
  const taxForm = useForm<TaxFormValues>({
    resolver: zodResolver(taxSchema),
    defaultValues: {
      tax_business_code: "55203",
      tax_authority_name: "",
      tax_authority_code: "",
      tax_declaration_kind: "FIRST",
      tax_declaration_supplement_no: "",
      tax_business_address: "",
      tax_business_district: "",
      tax_business_province: "",
      tax_threshold_vnd: "500000000",
      tax_vat_rate: "0.05",
      tax_pit_rate: "0.02",
      tax_law_reference: "Luật GTGT 48/2024 + Luật TNCN 2025 (01/01/2026)",
    },
  });

  // ── Bank + Prices form ────────────────────────────────────────────────────────
  const bankForm = useForm<BankFormValues>({
    resolver: zodResolver(bankSchema),
    defaultValues: {
      bank_short_code: "",
      bank_account_number: "",
      bank_account_name: "",
      sepay_webhook_token: "",
    },
  });

  // ── Populate forms when config loads ─────────────────────────────────────────
  useEffect(() => {
    if (!config) return;

    generalForm.reset({
      website_name: config.website_name ?? "",
      contact_phone: config.contact_phone ?? "",
      contact_email: config.contact_email ?? "",
      address: config.address ?? "",
      logo_url: config.logo_url ?? "",
    });

    bankForm.reset({
      bank_short_code: config.bank_short_code ?? "",
      bank_account_number: config.bank_account_number ?? "",
      bank_account_name: config.bank_account_name ?? "",
      sepay_webhook_token: "",  // not returned for security
    });

    taxForm.reset({
      tax_business_code: config.tax_business_code ?? "55203",
      tax_authority_name: config.tax_authority_name ?? "",
      tax_authority_code: config.tax_authority_code ?? "",
      tax_declaration_kind: config.tax_declaration_kind ?? "FIRST",
      tax_declaration_supplement_no: config.tax_declaration_supplement_no != null
        ? String(config.tax_declaration_supplement_no)
        : "",
      tax_business_address: config.tax_business_address ?? "",
      tax_business_district: config.tax_business_district ?? "",
      tax_business_province: config.tax_business_province ?? "",
      tax_threshold_vnd: String((config as { tax_threshold_vnd?: number }).tax_threshold_vnd ?? 500000000),
      tax_vat_rate: String((config as { tax_vat_rate?: number }).tax_vat_rate ?? 0.05),
      tax_pit_rate: String((config as { tax_pit_rate?: number }).tax_pit_rate ?? 0.02),
      tax_law_reference: (config as { tax_law_reference?: string }).tax_law_reference ??
        "Luật GTGT 48/2024 + Luật TNCN 2025 (01/01/2026)",
    });

    // Payment fields are not returned by the API for security — keep blank
  }, [config]); // eslint-disable-line react-hooks/exhaustive-deps

  // ── Handlers ──────────────────────────────────────────────────────────────────
  const mutateConfig = (payload: Record<string, unknown>) => {
    updateMutation.mutate(payload, {
      onSuccess: () => toast.success("Lưu cài đặt thành công"),
      onError: (err: Error) =>
        toast.error(err.message ?? "Lưu cài đặt thất bại"),
    });
  };

  const handleGeneralSubmit = (values: GeneralFormValues) => {
    const payload: Record<string, unknown> = {};
    if (values.website_name !== undefined) payload.website_name = values.website_name;
    if (values.contact_phone !== undefined) payload.contact_phone = values.contact_phone;
    if (values.contact_email !== undefined) payload.contact_email = values.contact_email;
    if (values.address !== undefined) payload.address = values.address;
    if (values.logo_url !== undefined) payload.logo_url = values.logo_url;
    mutateConfig(payload);
  };

  const handlePaymentSubmit = (values: PaymentFormValues) => {
    const payload: Record<string, unknown> = {};
    if (values.payment_api_key !== undefined)
      payload.payment_api_key = values.payment_api_key;
    if (values.payment_secret_key !== undefined)
      payload.payment_secret_key = values.payment_secret_key;
    if (values.payment_return_url !== undefined)
      payload.payment_return_url = values.payment_return_url;
    if (values.momo_partner_code !== undefined)
      payload.momo_partner_code = values.momo_partner_code;
    mutateConfig(payload);
  };

  const handleTaxSubmit = (values: TaxFormValues) => {
    const payload: Record<string, unknown> = {};
    payload.tax_business_code = values.tax_business_code;
    payload.tax_authority_name = values.tax_authority_name ?? "";
    payload.tax_authority_code = values.tax_authority_code ?? "";
    payload.tax_declaration_kind = values.tax_declaration_kind;
    payload.tax_declaration_supplement_no = values.tax_declaration_supplement_no
      ? Number(values.tax_declaration_supplement_no)
      : null;
    payload.tax_business_address = values.tax_business_address ?? "";
    payload.tax_business_district = values.tax_business_district ?? "";
    payload.tax_business_province = values.tax_business_province ?? "";
    if (values.tax_threshold_vnd) payload.tax_threshold_vnd = Number(values.tax_threshold_vnd);
    if (values.tax_vat_rate) payload.tax_vat_rate = Number(values.tax_vat_rate);
    if (values.tax_pit_rate) payload.tax_pit_rate = Number(values.tax_pit_rate);
    if (values.tax_law_reference !== undefined) payload.tax_law_reference = values.tax_law_reference;
    mutateConfig(payload);
  };

  const handleBankSubmit = (values: BankFormValues) => {
    const payload: Record<string, unknown> = {};
    if (values.bank_short_code !== undefined) payload.bank_short_code = values.bank_short_code;
    if (values.bank_account_number !== undefined) payload.bank_account_number = values.bank_account_number;
    if (values.bank_account_name !== undefined) payload.bank_account_name = values.bank_account_name;
    if (values.sepay_webhook_token?.trim()) payload.sepay_webhook_token = values.sepay_webhook_token.trim();
    mutateConfig(payload);
  };

  const isSaving = updateMutation.isPending;

  // ── Loading skeleton ──────────────────────────────────────────────────────────
  if (isLoading) {
    return (
      <div className="space-y-6">
        <PageHeader title="Cài đặt hệ thống" />
        <div className="space-y-4">
          {Array.from({ length: 5 }).map((_, i) => (
            <Skeleton key={i} className="h-10 w-full" />
          ))}
        </div>
      </div>
    );
  }

  // ── Render ────────────────────────────────────────────────────────────────────
  return (
    <div className="space-y-6 animate-fade-in">
      <PageHeader
        title="Cài đặt hệ thống"
        description={
          adminUnscoped
            ? "Chọn chủ trọ để xem/sửa cài đặt riêng. Không chọn = cài đặt mặc định toàn hệ thống."
            : "Cấu hình thông tin và các tham số hoạt động của hệ thống"
        }
      />

      {adminUnscoped && (
        <Card className="rounded-2xl">
          <CardContent className="space-y-2 p-4">
            <label className="text-[13px] font-semibold">Chủ trọ</label>
            <Select
              value={selectedLandlordId ? String(selectedLandlordId) : "__own__"}
              onValueChange={(v) =>
                setSelectedLandlordId(v === "__own__" ? null : Number(v))
              }
            >
              <SelectTrigger className="rounded-xl h-11 text-[15px] sm:max-w-md">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="__own__">
                  Cài đặt mặc định toàn hệ thống (admin)
                </SelectItem>
                {landlords.map((l) => (
                  <SelectItem key={l.account_id} value={String(l.account_id)}>
                    {l.full_name} (@{l.username}){l.status === 0 ? " — đã khoá" : ""}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            {selectedLandlordId && (
              <p className="text-xs text-muted-foreground">
                Đang chỉnh cấu hình riêng cho landlord_account_id={selectedLandlordId}.
              </p>
            )}
          </CardContent>
        </Card>
      )}

      <Tabs defaultValue="general" className="space-y-4">
        <TabsList className="grid w-full grid-cols-4 sm:w-auto sm:inline-flex">
          <TabsTrigger value="general">Thông tin chung</TabsTrigger>
          <TabsTrigger value="payment">Thanh toán</TabsTrigger>
          <TabsTrigger value="bank">Ngân hàng</TabsTrigger>
          <TabsTrigger value="tax">Thuế 2026</TabsTrigger>
        </TabsList>

        {/* ── Tab 1: General ────────────────────────────────────────────────── */}
        <TabsContent value="general">
          <Card className="rounded-2xl">
            <CardHeader>
              <CardTitle>Thông tin chung</CardTitle>
              <CardDescription>
                Cấu hình tên website, thông tin liên hệ và địa chỉ
              </CardDescription>
            </CardHeader>
            <CardContent>
              <Form {...generalForm}>
                <form
                  onSubmit={generalForm.handleSubmit(handleGeneralSubmit)}
                  className="space-y-4"
                >
                  <FormField
                    control={generalForm.control}
                    name="website_name"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Tên website</FormLabel>
                        <FormControl>
                          <Input className="rounded-xl h-11 text-[15px]" placeholder="QuanLyTro" {...field} />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <FormField
                    control={generalForm.control}
                    name="contact_phone"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Số điện thoại liên hệ</FormLabel>
                        <FormControl>
                          <Input className="rounded-xl h-11 text-[15px]" placeholder="0901234567" {...field} />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <FormField
                    control={generalForm.control}
                    name="contact_email"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Email liên hệ</FormLabel>
                        <FormControl>
                          <Input
                            className="rounded-xl h-11 text-[15px]"
                            type="email"
                            placeholder="admin@example.com"
                            {...field}
                          />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <FormField
                    control={generalForm.control}
                    name="address"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Địa chỉ</FormLabel>
                        <FormControl>
                          <Input className="rounded-xl h-11 text-[15px]" placeholder="123 Đường ABC, Quận 1, TP.HCM" {...field} />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <FormField
                    control={generalForm.control}
                    name="logo_url"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>URL logo</FormLabel>
                        <FormControl>
                          <Input className="rounded-xl h-11 text-[15px]" placeholder="https://example.com/logo.png" {...field} />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <div className="pt-2">
                    <Button type="submit" className="rounded-xl h-11 text-[15px] font-semibold btn-press tap-target" disabled={isSaving}>
                      <Save className="mr-2 h-4 w-4" />
                      {isSaving ? "Đang lưu..." : "Lưu"}
                    </Button>
                  </div>
                </form>
              </Form>
            </CardContent>
          </Card>
        </TabsContent>

        {/* ── Tab 2: Payment ────────────────────────────────────────────────── */}
        <TabsContent value="payment">
          <Card className="rounded-2xl">
            <CardHeader>
              <CardTitle>Cài đặt thanh toán</CardTitle>
              <CardDescription>
                Cấu hình khóa API cổng thanh toán và tích hợp MoMo
              </CardDescription>
            </CardHeader>
            <CardContent>
              <Form {...paymentForm}>
                <form
                  onSubmit={paymentForm.handleSubmit(handlePaymentSubmit)}
                  className="space-y-4"
                >
                  <FormField
                    control={paymentForm.control}
                    name="payment_api_key"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>API Key</FormLabel>
                        <FormControl>
                          <Input
                            className="rounded-xl h-11 text-[15px]"
                            type="password"
                            placeholder="Nhập API key"
                            {...field}
                          />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <FormField
                    control={paymentForm.control}
                    name="payment_secret_key"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Secret Key</FormLabel>
                        <FormControl>
                          <Input
                            className="rounded-xl h-11 text-[15px]"
                            type="password"
                            placeholder="Nhập secret key"
                            {...field}
                          />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <FormField
                    control={paymentForm.control}
                    name="payment_return_url"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Return URL</FormLabel>
                        <FormControl>
                          <Input
                            className="rounded-xl h-11 text-[15px]"
                            placeholder="https://yoursite.com/payment/callback"
                            {...field}
                          />
                        </FormControl>
                        <FormDescription>
                          URL callback sau khi thanh toán hoàn tất
                        </FormDescription>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <FormField
                    control={paymentForm.control}
                    name="momo_partner_code"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>MoMo Partner Code</FormLabel>
                        <FormControl>
                          <Input className="rounded-xl h-11 text-[15px]" placeholder="MOMO_PARTNER_CODE" {...field} />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <div className="pt-2">
                    <Button type="submit" className="rounded-xl h-11 text-[15px] font-semibold btn-press tap-target" disabled={isSaving}>
                      <Save className="mr-2 h-4 w-4" />
                      {isSaving ? "Đang lưu..." : "Lưu"}
                    </Button>
                  </div>
                </form>
              </Form>
            </CardContent>
          </Card>
        </TabsContent>

        {/* ── Tab 3: Bank VietQR ────────────────────────────────────────────── */}
        <TabsContent value="bank">
          <Card className="rounded-2xl">
            <CardHeader>
              <CardTitle>Ngân hàng VietQR</CardTitle>
              <CardDescription>
                Cấu hình tài khoản nhận thanh toán qua QR cho hệ thống
              </CardDescription>
            </CardHeader>
            <CardContent>
              <Form {...bankForm}>
                <form
                  onSubmit={bankForm.handleSubmit(handleBankSubmit)}
                  className="space-y-4"
                >
                  {/* Bank fields */}
                  <FormField
                    control={bankForm.control}
                    name="bank_short_code"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Mã ngân hàng</FormLabel>
                        <FormControl>
                          <Input className="rounded-xl h-11 text-[15px]" placeholder="VCB, TCB, MB, OCB, ACB, ..." {...field} />
                        </FormControl>
                        <FormDescription>
                          Viết tắt tên ngân hàng — hệ thống tự tra cứu BIN. Ví dụ: VCB, TCB, MB, OCB
                        </FormDescription>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <FormField
                    control={bankForm.control}
                    name="bank_account_number"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Số tài khoản</FormLabel>
                        <FormControl>
                          <Input className="rounded-xl h-11 text-[15px]" placeholder="0123456789" {...field} />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <FormField
                    control={bankForm.control}
                    name="bank_account_name"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Tên chủ tài khoản</FormLabel>
                        <FormControl>
                          <Input className="rounded-xl h-11 text-[15px]" placeholder="NGUYEN VAN A" {...field} />
                        </FormControl>
                        <FormDescription>
                          Viết IN HOA, không dấu — đúng như trên thẻ ngân hàng
                        </FormDescription>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <FormField
                    control={bankForm.control}
                    name="sepay_webhook_token"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>SePay Webhook Token</FormLabel>
                        <FormControl>
                          <Input
                            className="rounded-xl h-11 text-[15px]"
                            type="password"
                            placeholder="Nhập token để xác thực callback từ SePay"
                            {...field}
                          />
                        </FormControl>
                        <FormDescription>
                          Token bí mật dùng để xác thực webhook nhận từ SePay. Để trống nếu chưa dùng SePay.
                        </FormDescription>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <div className="pt-2">
                    <Button type="submit" className="rounded-xl h-11 text-[15px] font-semibold btn-press tap-target" disabled={isSaving}>
                      <Save className="mr-2 h-4 w-4" />
                      {isSaving ? "Đang lưu..." : "Lưu"}
                    </Button>
                  </div>
                </form>
              </Form>
            </CardContent>
          </Card>
        </TabsContent>

        {/* ── Tab 4: Tax ────────────────────────────────────────────────── */}
        <TabsContent value="tax">
          <Card className="rounded-2xl">
            <CardHeader>
              <CardTitle>Thuế cho thuê (VN 2026)</CardTitle>
              <CardDescription>
                Luật GTGT 48/2024 + Luật TNCN 2025 (hiệu lực 01/01/2026). Mặc định mã 55203 (Nhà trọ, phòng trọ) — GTGT 5%, TNCN 2%, mẫu 01/CNKD.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <Form {...taxForm}>
                <form
                  onSubmit={taxForm.handleSubmit(handleTaxSubmit)}
                  className="space-y-4"
                >
                  <FormField
                    control={taxForm.control}
                    name="tax_business_code"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Mã ngành đăng ký thuế</FormLabel>
                        <Select onValueChange={field.onChange} value={field.value}>
                          <FormControl>
                            <SelectTrigger className="rounded-xl h-11 text-[15px]">
                              <SelectValue />
                            </SelectTrigger>
                          </FormControl>
                          <SelectContent>
                            <SelectItem value="55203">55203 - Nhà trọ, phòng trọ và cơ sở lưu trú tương tự</SelectItem>
                            <SelectItem value="5520">5520 - Lưu trú ngắn ngày</SelectItem>
                            <SelectItem value="5590">5590 - Cơ sở lưu trú khác</SelectItem>
                          </SelectContent>
                        </Select>
                        <FormDescription>
                          Chọn đúng mã ngành đã đăng ký với chi cục thuế. Hệ thống sẽ chọn mẫu tờ khai và tỷ lệ TNCN tương ứng.
                        </FormDescription>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <div className="grid gap-4 md:grid-cols-2">
                    <FormField
                      control={taxForm.control}
                      name="tax_authority_name"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel>Cơ quan thuế quản lý</FormLabel>
                          <FormControl>
                            <Input className="rounded-xl h-11 text-[15px]" placeholder="Chi cục Thuế khu vực..." {...field} />
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />
                    <FormField
                      control={taxForm.control}
                      name="tax_authority_code"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel>Mã cơ quan thuế</FormLabel>
                          <FormControl>
                            <Input className="rounded-xl h-11 text-[15px]" placeholder="Mã CQT" {...field} />
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />
                  </div>

                  <div className="grid gap-4 md:grid-cols-2">
                    <FormField
                      control={taxForm.control}
                      name="tax_declaration_kind"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel>Loại tờ khai</FormLabel>
                          <Select onValueChange={field.onChange} value={field.value}>
                            <FormControl>
                              <SelectTrigger className="rounded-xl h-11 text-[15px]">
                                <SelectValue />
                              </SelectTrigger>
                            </FormControl>
                            <SelectContent>
                              <SelectItem value="FIRST">Lần đầu</SelectItem>
                              <SelectItem value="SUPPLEMENT">Bổ sung</SelectItem>
                            </SelectContent>
                          </Select>
                          <FormMessage />
                        </FormItem>
                      )}
                    />
                    <FormField
                      control={taxForm.control}
                      name="tax_declaration_supplement_no"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel>Lần bổ sung</FormLabel>
                          <FormControl>
                            <Input className="rounded-xl h-11 text-[15px]" type="number" min={1} placeholder="1" {...field} />
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />
                  </div>

                  <FormField
                    control={taxForm.control}
                    name="tax_business_address"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Địa điểm kinh doanh/cho thuê</FormLabel>
                        <FormControl>
                          <Input className="rounded-xl h-11 text-[15px]" placeholder="Số nhà, đường, phường/xã" {...field} />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <div className="grid gap-4 md:grid-cols-2">
                    <FormField
                      control={taxForm.control}
                      name="tax_business_district"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel>Quận/Huyện</FormLabel>
                          <FormControl>
                            <Input className="rounded-xl h-11 text-[15px]" placeholder="Quận/Huyện" {...field} />
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />
                    <FormField
                      control={taxForm.control}
                      name="tax_business_province"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel>Tỉnh/Thành phố</FormLabel>
                          <FormControl>
                            <Input className="rounded-xl h-11 text-[15px]" placeholder="Tỉnh/Thành phố" {...field} />
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />
                  </div>

                  <FormField
                    control={taxForm.control}
                    name="tax_threshold_vnd"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Ngưỡng miễn thuế (VND/năm)</FormLabel>
                        <FormControl>
                          <Input
                            className="rounded-xl h-11 text-[15px]"
                            type="number"
                            min={0}
                            placeholder="500000000"
                            {...field}
                          />
                        </FormControl>
                        <FormDescription>
                          Mặc định 500,000,000 VND/năm. Đổi nếu pháp luật cập nhật.
                        </FormDescription>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <FormField
                    control={taxForm.control}
                    name="tax_vat_rate"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Tỷ lệ thuế GTGT</FormLabel>
                        <FormControl>
                          <Input
                            className="rounded-xl h-11 text-[15px]"
                            type="number"
                            step="0.001"
                            min={0}
                            max={1}
                            placeholder="0.05"
                            {...field}
                          />
                        </FormControl>
                        <FormDescription>Dạng thập phân. 0.05 = 5%.</FormDescription>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <FormField
                    control={taxForm.control}
                    name="tax_pit_rate"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Tỷ lệ thuế TNCN</FormLabel>
                        <FormControl>
                          <Input
                            className="rounded-xl h-11 text-[15px]"
                            type="number"
                            step="0.001"
                            min={0}
                            max={1}
                            placeholder="0.05"
                            {...field}
                          />
                        </FormControl>
                        <FormDescription>Dạng thập phân. 0.05 = 5%.</FormDescription>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <FormField
                    control={taxForm.control}
                    name="tax_law_reference"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Căn cứ pháp lý</FormLabel>
                        <FormControl>
                          <Input
                            className="rounded-xl h-11 text-[15px]"
                            placeholder="Luật GTGT 48/2024..."
                            {...field}
                          />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <div className="pt-2">
                    <Button type="submit" className="rounded-xl h-11 text-[15px] font-semibold btn-press tap-target" disabled={isSaving}>
                      <Save className="mr-2 h-4 w-4" />
                      {isSaving ? "Đang lưu..." : "Lưu"}
                    </Button>
                  </div>
                </form>
              </Form>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
