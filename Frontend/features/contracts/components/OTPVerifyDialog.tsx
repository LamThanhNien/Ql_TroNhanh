"use client";

import { useState, useRef, useCallback, useEffect } from "react";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Loader2 } from "lucide-react";

interface OTPVerifyDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onVerify: (otp: string) => void;
  onResend: () => void;
  isPending: boolean;
  isResending: boolean;
}

interface OTPVerifyDialogBodyProps {
  onOpenChange: (open: boolean) => void;
  onVerify: (otp: string) => void;
  onResend: () => void;
  isPending: boolean;
  isResending: boolean;
}

const OTP_LENGTH = 6;

export function OTPVerifyDialog({
  open,
  onOpenChange,
  onVerify,
  onResend,
  isPending,
  isResending,
}: OTPVerifyDialogProps) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      {open ? (
        <OTPVerifyDialogBody
          onOpenChange={onOpenChange}
          onVerify={onVerify}
          onResend={onResend}
          isPending={isPending}
          isResending={isResending}
        />
      ) : null}
    </Dialog>
  );
}

function OTPVerifyDialogBody({
  onOpenChange,
  onVerify,
  onResend,
  isPending,
  isResending,
}: OTPVerifyDialogBodyProps) {
  const [digits, setDigits] = useState<string[]>(() => Array(OTP_LENGTH).fill(""));
  const [cooldown, setCooldown] = useState(60);
  const inputRefs = useRef<(HTMLInputElement | null)[]>([]);

  useEffect(() => {
    if (cooldown <= 0) return;
    const timer = setInterval(() => setCooldown((current) => current - 1), 1000);
    return () => clearInterval(timer);
  }, [cooldown]);

  const focusInput = useCallback((index: number) => {
    inputRefs.current[index]?.focus();
  }, []);

  const handleChange = useCallback(
    (index: number, value: string) => {
      if (!/^\d*$/.test(value)) return;

      const digit = value.slice(-1);
      setDigits((currentDigits) => {
        const nextDigits = [...currentDigits];
        nextDigits[index] = digit;
        return nextDigits;
      });

      if (digit && index < OTP_LENGTH - 1) {
        focusInput(index + 1);
      }
    },
    [focusInput]
  );

  const handleKeyDown = useCallback(
    (index: number, event: React.KeyboardEvent) => {
      if (event.key !== "Backspace") return;

      setDigits((currentDigits) => {
        if (currentDigits[index] || index === 0) {
          return currentDigits;
        }

        focusInput(index - 1);
        return currentDigits;
      });
    },
    [focusInput]
  );

  const handlePaste = useCallback(
    (event: React.ClipboardEvent) => {
      event.preventDefault();
      const pasted = event.clipboardData.getData("text").replace(/\D/g, "").slice(0, OTP_LENGTH);
      if (!pasted) return;

      const nextDigits = Array(OTP_LENGTH).fill("");
      for (let index = 0; index < pasted.length; index += 1) {
        nextDigits[index] = pasted[index];
      }

      setDigits(nextDigits);
      focusInput(Math.min(pasted.length, OTP_LENGTH - 1));
    },
    [focusInput]
  );

  const otpCode = digits.join("");
  const isComplete = otpCode.length === OTP_LENGTH;

  const handleSubmit = () => {
    if (isComplete) {
      onVerify(otpCode);
    }
  };

  const handleResend = () => {
    onResend();
    setCooldown(60);
    setDigits(Array(OTP_LENGTH).fill(""));
    focusInput(0);
  };

  return (
    <DialogContent className="rounded-2xl sm:max-w-md">
      <DialogHeader>
        <DialogTitle>Xác thực OTP</DialogTitle>
        <DialogDescription>
          Mã OTP đã được gửi đến số điện thoại của bạn. Vui lòng nhập mã 6 chữ số để xác nhận chữ ký.
        </DialogDescription>
      </DialogHeader>

      <div className="flex justify-center gap-2 py-4" onPaste={handlePaste}>
        {digits.map((digit, index) => (
          <Input
            key={index}
            ref={(element) => {
              inputRefs.current[index] = element;
            }}
            type="text"
            inputMode="numeric"
            maxLength={1}
            value={digit}
            onChange={(event) => handleChange(index, event.target.value)}
            onKeyDown={(event) => handleKeyDown(index, event)}
            className="rounded-xl h-12 text-[15px] border-2 h-14 w-12 text-center font-mono text-2xl"
            autoFocus={index === 0}
          />
        ))}
      </div>

      <div className="text-center text-sm text-muted-foreground">
        {cooldown > 0 ? (
          <span>Gửi lại mã sau {cooldown}s</span>
        ) : (
          <Button
            variant="link"
            size="sm"
            onClick={handleResend}
            disabled={isResending}
            className="rounded-xl h-11 text-[15px] font-semibold btn-press h-auto p-0"
          >
            {isResending ? "Đang gửi..." : "Gửi lại mã OTP"}
          </Button>
        )}
      </div>

      <DialogFooter>
        <Button variant="outline" onClick={() => onOpenChange(false)} className="rounded-xl h-11 text-[15px] font-semibold btn-press">
          Hủy
        </Button>
        <Button onClick={handleSubmit} disabled={!isComplete || isPending} className="rounded-xl h-11 text-[15px] font-semibold btn-press">
          {isPending ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : null}
          Xác nhận
        </Button>
      </DialogFooter>
    </DialogContent>
  );
}
