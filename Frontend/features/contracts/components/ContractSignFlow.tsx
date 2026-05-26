"use client";

import { useState } from "react";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { SignatureCanvas } from "./SignatureCanvas";
import { OTPVerifyDialog } from "./OTPVerifyDialog";
import { CheckCircle2 } from "lucide-react";
import { Button } from "@/components/ui/button";

type Step = "sign" | "otp" | "done";

interface ContractSignFlowProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  contractId: number;
  onSign: (contractId: number, signatureImage: string) => Promise<void>;
  onVerify: (contractId: number, otpCode: string) => Promise<void>;
  onResend: (contractId: number) => Promise<void>;
  isSignPending: boolean;
  isVerifyPending: boolean;
  isResendPending: boolean;
  startAtOtp?: boolean;
}

export function ContractSignFlow({
  open,
  onOpenChange,
  contractId,
  onSign,
  onVerify,
  onResend,
  isSignPending,
  isVerifyPending,
  isResendPending,
  startAtOtp = false,
}: ContractSignFlowProps) {
  const [step, setStep] = useState<Step>(startAtOtp ? "otp" : "sign");

  const handleOpenChange = (v: boolean) => {
    if (!v) setStep(startAtOtp ? "otp" : "sign");
    onOpenChange(v);
  };

  const handleSignatureSave = async (dataUrl: string) => {
    await onSign(contractId, dataUrl);
    setStep("otp");
  };

  const handleVerify = async (otpCode: string) => {
    await onVerify(contractId, otpCode);
    setStep("done");
  };

  const handleResend = async () => {
    await onResend(contractId);
  };

  if (step === "otp") {
    return (
      <OTPVerifyDialog
        open={open}
        onOpenChange={handleOpenChange}
        onVerify={handleVerify}
        onResend={handleResend}
        isPending={isVerifyPending}
        isResending={isResendPending}
      />
    );
  }

  if (step === "done") {
    return (
      <Dialog open={open} onOpenChange={handleOpenChange}>
        <DialogContent className="sm:max-w-md">
          <div className="flex flex-col items-center gap-4 py-8">
            <CheckCircle2 className="h-16 w-16 text-green-500" />
            <h3 className="text-lg font-semibold">Ký hợp đồng thành công!</h3>
            <p className="text-sm text-muted-foreground text-center">
              Chữ ký của bạn đã được xác thực. Trạng thái hợp đồng đã được cập nhật.
            </p>
            <Button onClick={() => handleOpenChange(false)}>Đóng</Button>
          </div>
        </DialogContent>
      </Dialog>
    );
  }

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogContent className="sm:max-w-xl">
        <DialogHeader>
          <DialogTitle>Ký hợp đồng #{contractId}</DialogTitle>
          <DialogDescription>
            Vẽ chữ ký của bạn vào ô bên dưới. Sau khi xác nhận, hệ thống sẽ gửi mã OTP để xác thực.
          </DialogDescription>
        </DialogHeader>
        <SignatureCanvas
          onSave={handleSignatureSave}
        />
        {isSignPending && (
          <p className="text-sm text-muted-foreground text-center animate-pulse">
            Đang xử lý chữ ký...
          </p>
        )}
      </DialogContent>
    </Dialog>
  );
}
