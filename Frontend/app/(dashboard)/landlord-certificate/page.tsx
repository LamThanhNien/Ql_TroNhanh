"use client";

import { useRef, useState } from "react";
import { ShieldCheck, Trash2, Upload } from "lucide-react";
import { toast } from "sonner";

import {
  useDeleteLandlordCertificate,
  useLandlordCertificate,
  useUploadLandlordCertificate,
} from "@/features/landlord-certificate/hooks";
import { PageHeader } from "@/components/shared/PageHeader";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";

export default function LandlordCertificatePage() {
  const { data: cert, isLoading, refetch } = useLandlordCertificate();
  const uploadMutation = useUploadLandlordCertificate();
  const deleteMutation = useDeleteLandlordCertificate();

  const [file, setFile] = useState<File | null>(null);
  const [password, setPassword] = useState("");
  const fileInputRef = useRef<HTMLInputElement>(null);

  function handleUpload() {
    if (!file) {
      toast.error("Vui lòng chọn file .p12 hoặc .pfx");
      return;
    }
    if (!password.trim()) {
      toast.error("Vui lòng nhập mật khẩu file P12");
      return;
    }
    uploadMutation.mutate(
      { file, password },
      {
        onSuccess: () => {
          toast.success("Đã tải lên chứng thư số");
          setFile(null);
          setPassword("");
          if (fileInputRef.current) fileInputRef.current.value = "";
          void refetch();
        },
        onError: (error: Error) =>
          toast.error(error.message || "Tải lên thất bại"),
      },
    );
  }

  function handleDelete() {
    if (!confirm("Xóa chứng thư số? Sau khi xóa, bạn không thể ký hóa đơn cho đến khi tải lên cert mới.")) return;
    deleteMutation.mutate(undefined, {
      onSuccess: () => {
        toast.success("Đã xóa chứng thư");
        void refetch();
      },
    });
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6 animate-fade-in">
      <PageHeader
        title="Chứng thư số CA"
        description="Cấu hình chứng thư số (PKCS#12) dùng để ký hóa đơn điện tử theo Nghị định 123/2020 + Thông tư 78/2021."
      />

      <Card className="rounded-2xl">
        <CardHeader className="flex flex-row items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-full bg-primary/10">
            <ShieldCheck className="h-5 w-5 text-primary" />
          </div>
          <div>
            <CardTitle>Trạng thái chứng thư hiện tại</CardTitle>
            <CardDescription>
              Mỗi tài khoản chủ trọ chỉ giữ một chứng thư hoạt động.
            </CardDescription>
          </div>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="space-y-3">
              {Array.from({ length: 4 }).map((_, i) => (
                <Skeleton key={i} className="h-6 w-full" />
              ))}
            </div>
          ) : cert ? (
            <div className="space-y-2 text-sm">
              <Field label="Chủ thể (Subject)" value={cert.subject_dn} />
              <Field label="Phát hành bởi (Issuer)" value={cert.issuer_dn} />
              <Field label="Số serial" value={cert.serial} mono />
              <Field label="Hiệu lực từ" value={cert.valid_from} />
              <Field label="Hết hạn" value={cert.valid_to} highlight />
              <Field label="Tải lên lúc" value={cert.uploaded_at} />
              <div className="pt-3">
                <Button
                  variant="destructive"
                  onClick={handleDelete}
                  disabled={deleteMutation.isPending}
                >
                  <Trash2 className="mr-2 h-4 w-4" />
                  Xóa chứng thư
                </Button>
              </div>
            </div>
          ) : (
            <p className="text-sm text-muted-foreground">
              Chưa có chứng thư. Vui lòng tải lên bên dưới.
            </p>
          )}
        </CardContent>
      </Card>

      <Card className="rounded-2xl">
        <CardHeader>
          <CardTitle>Tải lên chứng thư mới</CardTitle>
          <CardDescription>
            Chọn file .p12 / .pfx do nhà cung cấp CA (VNPT-CA, FPT-CA, Viettel-CA, BKAV-CA…) cấp.
            Mật khẩu được mã hóa lưu trữ với khóa bí mật của hệ thống.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="cert-file">File chứng thư (.p12 / .pfx)</Label>
            <Input
              id="cert-file"
              ref={fileInputRef}
              type="file"
              accept=".p12,.pfx"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="cert-password">Mật khẩu file P12</Label>
            <Input
              id="cert-password"
              type="password"
              autoComplete="off"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Mật khẩu nhà cung cấp CA cấp khi xuất P12"
            />
          </div>
          <Button onClick={handleUpload} disabled={uploadMutation.isPending}>
            <Upload className="mr-2 h-4 w-4" />
            {uploadMutation.isPending ? "Đang tải lên..." : "Tải lên"}
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}

function Field({
  label,
  value,
  mono,
  highlight,
}: {
  label: string;
  value?: string | null;
  mono?: boolean;
  highlight?: boolean;
}) {
  return (
    <div className="grid grid-cols-1 gap-1 md:grid-cols-3">
      <span className="text-muted-foreground">{label}</span>
      <span
        className={[
          "md:col-span-2 break-words",
          mono ? "font-mono text-xs" : "",
          highlight ? "font-semibold" : "",
        ].join(" ")}
      >
        {value ?? "—"}
      </span>
    </div>
  );
}
