"use client";

import { useEffect, useId, useRef, useState } from "react";
import { Camera, Check, ImageUp, ScanLine, SquareX } from "lucide-react";

import type { CccdQrData } from "@/lib/cccd-qr";
import { parseCccdQrPayload } from "@/lib/cccd-qr";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

type Html5QrcodeInstance = {
  start: (
    cameraConfig: unknown,
    config: unknown,
    onSuccess: (decodedText: string) => void,
    onError?: (errorMessage: string) => void,
  ) => Promise<unknown>;
  stop: () => Promise<unknown>;
  clear: () => Promise<unknown>;
  scanFile: (file: File, showImage?: boolean) => Promise<string>;
};

interface CccdQrScannerProps {
  onApply: (data: CccdQrData) => void;
  title?: string;
  description?: string;
}

function PreviewRow({
  label,
  value,
}: {
  label: string;
  value?: string;
}) {
  return (
    <div className="space-y-1 rounded-md border bg-background px-3 py-2">
      <p className="text-[11px] uppercase tracking-[0.12em] text-muted-foreground">
        {label}
      </p>
      <p className="text-sm font-medium text-foreground">{value || "—"}</p>
    </div>
  );
}

export function CccdQrScanner({
  onApply,
  title = "Quét QR CCCD",
  description = "Hỗ trợ quét trực tiếp bằng camera hoặc tải ảnh CCCD để tự điền nhanh các trường cơ bản.",
}: CccdQrScannerProps) {
  const regionId = useId().replace(/[:]/g, "");
  const cameraRegionId = `${regionId}-camera`;
  const fileRegionId = `${regionId}-file`;
  const scannerRef = useRef<Html5QrcodeInstance | null>(null);

  const [activeTab, setActiveTab] = useState("camera");
  const [isStartingCamera, setIsStartingCamera] = useState(false);
  const [isCameraRunning, setIsCameraRunning] = useState(false);
  const [isDecodingImage, setIsDecodingImage] = useState(false);
  const [cameraError, setCameraError] = useState<string | null>(null);
  const [scanError, setScanError] = useState<string | null>(null);
  const [decodedData, setDecodedData] = useState<CccdQrData | null>(null);

  async function stopCamera() {
    const scanner = scannerRef.current;
    if (!scanner) {
      setIsCameraRunning(false);
      return;
    }

    try {
      await scanner.stop();
    } catch {
      // Ignore stop errors when the camera was never fully started.
    }

    try {
      await scanner.clear();
    } catch {
      // Ignore clear errors because the next start creates a fresh instance.
    }

    scannerRef.current = null;
    setIsCameraRunning(false);
  }

  function handleDecodedText(decodedText: string) {
    const parsed = parseCccdQrPayload(decodedText);
    if (!parsed) {
      setScanError(
        "Không nhận diện được dữ liệu CCCD từ mã QR này. Bạn có thể thử ảnh rõ hơn hoặc nhập tay.",
      );
      return;
    }

    setDecodedData(parsed);
    setScanError(null);
  }

  async function startCamera() {
    if (isStartingCamera || isCameraRunning) return;

    setIsStartingCamera(true);
    setScanError(null);
    setCameraError(null);

    try {
      const { Html5Qrcode } = await import("html5-qrcode");
      const scanner = new Html5Qrcode(cameraRegionId);
      scannerRef.current = scanner as unknown as Html5QrcodeInstance;

      await scanner.start(
        { facingMode: "environment" },
        { fps: 10, qrbox: { width: 240, height: 240 } },
        async (decodedText) => {
          handleDecodedText(decodedText);
          await stopCamera();
        },
        () => {},
      );

      setIsCameraRunning(true);
    } catch {
      scannerRef.current = null;
      setCameraError(
        "Không thể truy cập camera. Vui lòng kiểm tra quyền truy cập hoặc dùng tính năng quét ảnh.",
      );
      setActiveTab("upload");
    } finally {
      setIsStartingCamera(false);
    }
  }

  async function handleImageUpload(file?: File | null) {
    if (!file) return;

    setIsDecodingImage(true);
    setScanError(null);

    try {
      await stopCamera();
      const { Html5Qrcode } = await import("html5-qrcode");
      const scanner = new Html5Qrcode(fileRegionId) as unknown as Html5QrcodeInstance;
      const decodedText = await scanner.scanFile(file, true);
      handleDecodedText(decodedText);
      await scanner.clear();
    } catch (error) {
      const raw = error instanceof Error ? error.message : String(error);
      const isNoCode = /No MultiFormat Readers|NotFoundException|No QR code/i.test(raw);
      setScanError(
        isNoCode
          ? "Không tìm thấy mã QR trong ảnh. QR CCCD nằm ở mặt trước, góc trên bên phải. Hãy chụp rõ vùng có mã QR và thử lại."
          : raw || "Không thể đọc mã QR từ ảnh đã tải lên.",
      );
    } finally {
      setIsDecodingImage(false);
    }
  }

  useEffect(() => {
    if (activeTab !== "camera") {
      void stopCamera();
    }
  }, [activeTab]);

  useEffect(() => {
    return () => {
      void stopCamera();
    };
  }, []);

  return (
    <div className="space-y-4 rounded-xl border border-dashed bg-muted/20 p-4">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <ScanLine className="h-4 w-4 text-primary" />
            <p className="text-sm font-semibold">{title}</p>
          </div>
          <p className="text-sm text-muted-foreground">{description}</p>
        </div>
        <Badge variant={decodedData ? "default" : "outline"}>
          {decodedData ? "Đã đọc mã QR" : "Chưa có dữ liệu"}
        </Badge>
      </div>

      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList className="grid w-full grid-cols-2">
          <TabsTrigger value="camera">
            <Camera className="mr-2 h-4 w-4" />
            Camera
          </TabsTrigger>
          <TabsTrigger value="upload">
            <ImageUp className="mr-2 h-4 w-4" />
            Tải ảnh
          </TabsTrigger>
        </TabsList>

        <TabsContent value="camera" className="space-y-3">
          <div className="rounded-lg border bg-background p-3">
            <div
              id={cameraRegionId}
              className="min-h-[220px] overflow-hidden rounded-md bg-slate-950/90"
            />
          </div>
          <div className="flex flex-wrap gap-2">
            <Button
              type="button"
              onClick={() => void startCamera()}
              disabled={isStartingCamera || isCameraRunning}
            >
              <Camera className="mr-2 h-4 w-4" />
              {isStartingCamera ? "Đang mở camera..." : "Bắt đầu quét"}
            </Button>
            <Button
              type="button"
              variant="outline"
              onClick={() => void stopCamera()}
              disabled={!isCameraRunning}
            >
              <SquareX className="mr-2 h-4 w-4" />
              Dừng camera
            </Button>
          </div>
          {cameraError ? (
            <p className="text-sm text-destructive mt-1">{cameraError}</p>
          ) : null}
          <p className="text-xs text-muted-foreground">
            Đưa mã QR trên CCCD vào giữa khung. Khi đọc thành công, camera sẽ tự dừng.
          </p>
        </TabsContent>

        <TabsContent value="upload" className="space-y-3">
          <Input
            type="file"
            accept="image/*"
            onChange={(event) => void handleImageUpload(event.target.files?.[0])}
            disabled={isDecodingImage}
          />
          <div id={fileRegionId} className="hidden" />
          <p className="text-xs text-muted-foreground">
            Chọn ảnh chụp rõ phần mã QR ở mặt trước CCCD (góc trên bên phải). Ảnh không cần cắt quá sát, chỉ cần đủ nét.
          </p>
          {isDecodingImage ? (
            <p className="text-sm text-muted-foreground">Đang đọc mã QR từ ảnh...</p>
          ) : null}
        </TabsContent>
      </Tabs>

      {scanError ? (
        <div className="rounded-md border border-destructive/30 bg-destructive/5 px-3 py-2 text-sm text-destructive">
          {scanError}
        </div>
      ) : null}

      {decodedData ? (
        <div className="space-y-3 rounded-lg border bg-background p-3">
          <div className="flex items-center justify-between gap-3">
            <p className="text-sm font-semibold">Dữ liệu nhận diện được</p>
            <div className="flex gap-2">
              <Button
                type="button"
                variant="outline"
                onClick={() => setDecodedData(null)}
              >
                Xóa kết quả
              </Button>
              <Button type="button" onClick={() => onApply(decodedData)}>
                <Check className="mr-2 h-4 w-4" />
                Dùng dữ liệu này
              </Button>
            </div>
          </div>

          <div className="grid gap-3 md:grid-cols-2">
            <PreviewRow label="Số CCCD" value={decodedData.cccd} />
            <PreviewRow label="Họ và tên" value={decodedData.full_name} />
            <PreviewRow label="Ngày sinh" value={decodedData.date_of_birth} />
            <PreviewRow label="Giới tính" value={decodedData.gender} />
            <PreviewRow label="Quê quán" value={decodedData.place_of_origin} />
            <PreviewRow
              label="Nơi thường trú"
              value={decodedData.permanent_address}
            />
          </div>
        </div>
      ) : null}
    </div>
  );
}
