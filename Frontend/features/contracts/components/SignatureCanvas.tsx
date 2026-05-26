"use client";

import { useRef, useCallback } from "react";
import SignatureCanvasLib from "react-signature-canvas";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Eraser } from "lucide-react";

interface SignatureCanvasProps {
  onSave: (dataUrl: string) => void;
  width?: number;
  height?: number;
}

export function SignatureCanvas({ onSave, width = 600, height = 300 }: SignatureCanvasProps) {
  const sigRef = useRef<SignatureCanvasLib>(null);

  const handleClear = useCallback(() => {
    sigRef.current?.clear();
  }, []);

  const handleSave = useCallback(() => {
    if (!sigRef.current || sigRef.current.isEmpty()) return;
    const dataUrl = sigRef.current.getTrimmedCanvas().toDataURL("image/png");
    onSave(dataUrl);
  }, [onSave]);

  return (
    <Tabs defaultValue="draw">
      <TabsList className="w-full">
        <TabsTrigger value="draw" className="flex-1">Ký tay</TabsTrigger>
        <TabsTrigger value="upload" className="flex-1">Tải ảnh chữ ký</TabsTrigger>
      </TabsList>

      <TabsContent value="draw">
        <div className="space-y-3">
          <div className="border-2 border-dashed border-muted-foreground/30 rounded-lg overflow-hidden bg-white">
            <SignatureCanvasLib
              ref={sigRef}
              penColor="black"
              canvasProps={{
                width,
                height,
                className: "w-full cursor-crosshair",
                style: { width: "100%", height: `${height}px` },
              }}
            />
          </div>
          <div className="flex items-center justify-between">
            <p className="text-xs text-muted-foreground">
              Vui lòng ký tên vào ô trên bằng chuột hoặc bút cảm ứng
            </p>
            <div className="flex gap-2">
              <Button type="button" variant="outline" size="sm" onClick={handleClear}>
                <Eraser className="mr-1 h-4 w-4" />
                Xóa
              </Button>
              <Button type="button" size="sm" onClick={handleSave}>
                Xác nhận chữ ký
              </Button>
            </div>
          </div>
        </div>
      </TabsContent>

      <TabsContent value="upload" className="space-y-3">
        <Input
          type="file"
          accept="image/*"
          className="rounded-xl h-12"
          onChange={(e) => {
            const file = e.target.files?.[0];
            if (!file) return;
            const reader = new FileReader();
            reader.onload = (ev) => {
              const dataUrl = ev.target?.result as string;
              if (dataUrl) onSave(dataUrl);
            };
            reader.readAsDataURL(file);
          }}
        />
        <p className="text-sm text-muted-foreground">
          Tải lên ảnh chữ ký viết tay (JPG, PNG)
        </p>
      </TabsContent>
    </Tabs>
  );
}
