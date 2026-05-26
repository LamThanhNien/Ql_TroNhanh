"use client";

import { useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { toast } from "sonner";
import { ArrowLeft, CheckCircle2, Eye, PenTool, KeyRound } from "lucide-react";

import { useTenantSignContract, useTenantVerifySignature } from "@/features/tenant/hooks";
import { useContractPreview } from "@/features/tenant/hooks";
import { SignatureCanvas } from "@/features/contracts/components/SignatureCanvas";
import { OTPVerifyDialog } from "@/features/contracts/components/OTPVerifyDialog";
import { ContractPreview } from "@/features/contracts/components/ContractPreview";
import { PageHeader } from "@/components/shared/PageHeader";

import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";

type Step = "preview" | "sign" | "otp" | "done";

const STEPS = [
  { key: "preview", label: "Xem hợp đồng", icon: Eye },
  { key: "sign", label: "Ký tên", icon: PenTool },
  { key: "otp", label: "Xác thực OTP", icon: KeyRound },
] as const;

export default function TenantSignPage() {
  const params = useParams();
  const router = useRouter();
  const contractId = Number(params.contractId);

  const [step, setStep] = useState<Step>("preview");
  const [otpOpen, setOtpOpen] = useState(false);

  const { data: previewData, isLoading: previewLoading } = useContractPreview(contractId);
  const signMutation = useTenantSignContract();
  const verifyMutation = useTenantVerifySignature();

  const handleSignatureSave = async (dataUrl: string) => {
    try {
      await signMutation.mutateAsync({ contractId, signatureImage: dataUrl });
      toast.success("Đã gửi mã OTP xác thực");
      setStep("otp");
      setOtpOpen(true);
    } catch {
      toast.error("Ký hợp đồng thất bại");
    }
  };

  const handleVerify = async (otpCode: string) => {
    try {
      await verifyMutation.mutateAsync({ contractId, otpCode });
      toast.success("Xác thực chữ ký thành công!");
      setOtpOpen(false);
      setStep("done");
    } catch {
      toast.error("Mã OTP không đúng hoặc đã hết hạn");
    }
  };

  const handleResend = () => {
    toast.info("Vui lòng ký lại để nhận mã OTP mới");
    setOtpOpen(false);
    setStep("sign");
  };

  if (step === "done") {
    return (
      <div className="flex flex-col items-center justify-center gap-6 py-20 max-w-md mx-auto">
        <CheckCircle2 className="h-20 w-20 text-green-500" />
        <h2 className="text-2xl font-bold text-center">Ký hợp đồng thành công!</h2>
        <p className="text-muted-foreground text-center">
          Chữ ký của bạn đã được xác thực. Hợp đồng #{contractId} đã được cập nhật.
        </p>
        <Button onClick={() => router.push("/tenant")}>
          <ArrowLeft className="mr-2 h-4 w-4" />
          Quay lại trang chính
        </Button>
      </div>
    );
  }

  const currentStepIndex = step === "preview" ? 0 : step === "sign" ? 1 : 2;

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <PageHeader
        title={`Ký hợp đồng #${contractId}`}
        description="Đọc kỹ hợp đồng, ký tên và xác thực OTP để hoàn tất"
      />

      {/* Step indicator */}
      <div className="flex items-center gap-2">
        {STEPS.map((s, i) => {
          const Icon = s.icon;
          const isActive = currentStepIndex === i;
          const isDone = currentStepIndex > i;
          return (
            <div key={s.key} className="flex items-center gap-2 flex-1">
              <div className={`flex items-center gap-2 rounded-full px-3 py-1.5 text-xs font-medium transition-colors ${
                isActive ? "bg-primary text-primary-foreground" :
                isDone ? "bg-green-500 text-white" :
                "bg-muted text-muted-foreground"
              }`}>
                <Icon className="h-3 w-3" />
                <span className="hidden sm:inline">{s.label}</span>
              </div>
              {i < STEPS.length - 1 && (
                <div className={`flex-1 h-px ${isDone ? "bg-green-500" : "bg-muted"}`} />
              )}
            </div>
          );
        })}
      </div>

      {/* Step: Preview */}
      {step === "preview" && (
        <div className="space-y-4">
          {previewLoading ? (
            <div className="space-y-3">
              {Array.from({ length: 8 }).map((_, i) => (
                <Skeleton key={i} className="h-4 w-full" />
              ))}
            </div>
          ) : previewData ? (
            <ContractPreview data={previewData} />
          ) : (
            <p className="text-muted-foreground text-sm">Không thể tải nội dung hợp đồng.</p>
          )}
          <div className="flex justify-between pt-2">
            <Button variant="outline" onClick={() => router.back()}>
              <ArrowLeft className="mr-2 h-4 w-4" />
              Quay lại
            </Button>
            <Button onClick={() => setStep("sign")}>
              <PenTool className="mr-2 h-4 w-4" />
              Tiến hành ký hợp đồng
            </Button>
          </div>
        </div>
      )}

      {/* Step: Sign */}
      {step === "sign" && (
        <Card>
          <CardHeader>
            <CardTitle>Chữ ký điện tử</CardTitle>
            <CardDescription>
              Sử dụng chuột hoặc bút cảm ứng để ký tên vào ô bên dưới. Sau khi xác nhận, mã OTP sẽ được gửi đến số điện thoại đã đăng ký.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <SignatureCanvas onSave={handleSignatureSave} />
            {signMutation.isPending && (
              <p className="text-sm text-muted-foreground text-center mt-3 animate-pulse">
                Đang xử lý chữ ký...
              </p>
            )}
          </CardContent>
        </Card>
      )}

      {/* OTP dialog */}
      <OTPVerifyDialog
        open={otpOpen}
        onOpenChange={setOtpOpen}
        onVerify={handleVerify}
        onResend={handleResend}
        isPending={verifyMutation.isPending}
        isResending={false}
      />

      {step === "sign" && (
        <div className="flex justify-start">
          <Button variant="outline" onClick={() => setStep("preview")}>
            <ArrowLeft className="mr-2 h-4 w-4" />
            Xem lại hợp đồng
          </Button>
        </div>
      )}
    </div>
  );
}
