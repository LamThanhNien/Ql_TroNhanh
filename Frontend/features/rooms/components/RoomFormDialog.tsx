"use client";

import { useEffect, useState } from "react";
import Image from "next/image";
import { ImagePlus, Star, Trash2 } from "lucide-react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { toast } from "sonner";

import type {
  RoomCreate,
  RoomImageResponse,
  RoomResponse,
  RoomUpdate,
} from "@/features/rooms/types";
import {
  useRoomImages,
  useDeleteRoomImage,
  useSetPrimaryRoomImage,
  useUploadRoomImage,
} from "@/features/rooms/hooks";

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
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";

const roomSchema = z.object({
  room_number: z.string().min(1, "Số phòng không được để trống"),
  price: z
    .string()
    .min(1, "Giá không được để trống")
    .refine((value) => !Number.isNaN(Number(value)) && Number(value) > 0, {
      message: "Giá phải là số dương",
    }),
  area: z.string().optional(),
  description: z.string().optional(),
});

type RoomFormValues = z.infer<typeof roomSchema>;

type RoomSubmitPayload = RoomCreate | { id: number; data: RoomUpdate };

interface PendingUploadFile {
  id: string;
  file: File;
  previewUrl: string;
}

interface RoomFormDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  editingRoom: RoomResponse | null;
  onSubmit: (payload: RoomSubmitPayload) => Promise<RoomResponse>;
  isPending: boolean;
}

function ExistingImageCard({
  image,
  onSetPrimary,
  onDelete,
  disabled,
}: {
  image: RoomImageResponse;
  onSetPrimary: () => void;
  onDelete: () => void;
  disabled: boolean;
}) {
  return (
    <div className="space-y-3 rounded-xl border bg-background p-3">
      <div className="aspect-[4/3] overflow-hidden rounded-lg bg-muted">
        <Image
          src={image.image_url}
          alt={image.file_name}
          width={640}
          height={480}
          className="h-full w-full object-cover"
        />
      </div>
      <div className="space-y-2">
        <div className="flex items-center justify-between gap-2">
          <p className="truncate text-sm font-medium">{image.file_name}</p>
          {image.is_primary ? <Badge>Ảnh chính</Badge> : null}
        </div>
        <div className="flex gap-2">
          <Button
            type="button"
            variant={image.is_primary ? "secondary" : "outline"}
            size="sm"
            onClick={onSetPrimary}
            disabled={disabled || image.is_primary}
           className="rounded-xl h-11 text-[15px] font-semibold btn-press">
            <Star className="mr-2 h-4 w-4" />
            Ảnh chính
          </Button>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={onDelete}
            disabled={disabled}
           className="rounded-xl h-11 text-[15px] font-semibold btn-press">
            <Trash2 className="mr-2 h-4 w-4" />
            Xóa
          </Button>
        </div>
      </div>
    </div>
  );
}

function PendingImageCard({
  image,
  isPrimary,
  onSetPrimary,
  onRemove,
  disabled,
}: {
  image: PendingUploadFile;
  isPrimary: boolean;
  onSetPrimary: () => void;
  onRemove: () => void;
  disabled: boolean;
}) {
  return (
    <div className="space-y-3 rounded-xl border border-dashed bg-background p-3">
      <div className="aspect-[4/3] overflow-hidden rounded-lg bg-muted">
        <Image
          src={image.previewUrl}
          alt={image.file.name}
          width={640}
          height={480}
          className="h-full w-full object-cover"
        />
      </div>
      <div className="space-y-2">
        <div className="flex items-center justify-between gap-2">
          <p className="truncate text-sm font-medium">{image.file.name}</p>
          {isPrimary ? <Badge>Ảnh chính mới</Badge> : null}
        </div>
        <div className="flex gap-2">
          <Button
            type="button"
            variant={isPrimary ? "secondary" : "outline"}
            size="sm"
            onClick={onSetPrimary}
            disabled={disabled}
           className="rounded-xl h-11 text-[15px] font-semibold btn-press">
            <Star className="mr-2 h-4 w-4" />
            Đặt chính
          </Button>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={onRemove}
            disabled={disabled}
           className="rounded-xl h-11 text-[15px] font-semibold btn-press">
            <Trash2 className="mr-2 h-4 w-4" />
            Bỏ
          </Button>
        </div>
      </div>
    </div>
  );
}

export function RoomFormDialog({
  open,
  onOpenChange,
  editingRoom,
  onSubmit,
  isPending,
}: RoomFormDialogProps) {
  const form = useForm<RoomFormValues>({
    resolver: zodResolver(roomSchema),
    defaultValues: {
      room_number: "",
      price: "",
      area: "",
      description: "",
    },
  });

  const { data: roomImages, refetch: refetchRoomImages } = useRoomImages(
    editingRoom?.room_id,
  );
  const uploadImageMutation = useUploadRoomImage();
  const deleteImageMutation = useDeleteRoomImage();
  const setPrimaryImageMutation = useSetPrimaryRoomImage();

  const [pendingImages, setPendingImages] = useState<PendingUploadFile[]>([]);
  const [pendingPrimaryId, setPendingPrimaryId] = useState<string | null>(null);
  const existingImages = editingRoom ? (roomImages ?? editingRoom.images ?? []) : [];

  const isBusy =
    isPending ||
    uploadImageMutation.isPending ||
    deleteImageMutation.isPending ||
    setPrimaryImageMutation.isPending;

  function clearPendingImages(imagesToClear: PendingUploadFile[] = pendingImages) {
    imagesToClear.forEach((image) => URL.revokeObjectURL(image.previewUrl));
    setPendingImages([]);
    setPendingPrimaryId(null);
  }

  useEffect(() => {
    if (!open) return;

    if (editingRoom) {
      form.reset({
        room_number: editingRoom.room_number,
        price: String(editingRoom.price),
        area: editingRoom.area != null ? String(editingRoom.area) : "",
        description: editingRoom.description ?? "",
      });
    } else {
      form.reset({
        room_number: "",
        price: "",
        area: "",
        description: "",
      });
    }
  }, [open, editingRoom, form]);

  function appendPendingFiles(fileList: FileList | null) {
    if (!fileList?.length) return;

    const nextImages = Array.from(fileList).map((file) => ({
      id: `${file.name}-${file.size}-${crypto.randomUUID()}`,
      file,
      previewUrl: URL.createObjectURL(file),
    }));

    setPendingImages((current) => {
      const merged = [...current, ...nextImages];
      if (!pendingPrimaryId && current.length === 0 && merged.length > 0 && existingImages.length === 0) {
        setPendingPrimaryId(merged[0].id);
      }
      return merged;
    });
  }

  function removePendingImage(imageId: string) {
    setPendingImages((current) => {
      const target = current.find((image) => image.id === imageId);
      if (target) URL.revokeObjectURL(target.previewUrl);

      const next = current.filter((image) => image.id !== imageId);
      if (pendingPrimaryId === imageId) {
        setPendingPrimaryId(next[0]?.id ?? null);
      }
      return next;
    });
  }

  async function handleSetPrimaryImage(image: RoomImageResponse) {
    if (!editingRoom) return;
    try {
      await setPrimaryImageMutation.mutateAsync({
        roomId: editingRoom.room_id,
        imageId: image.image_id,
      });
      await refetchRoomImages();
      toast.success("Đã cập nhật ảnh chính");
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Không thể cập nhật ảnh chính");
    }
  }

  async function handleDeleteImage(image: RoomImageResponse) {
    if (!editingRoom) return;
    try {
      await deleteImageMutation.mutateAsync({
        roomId: editingRoom.room_id,
        imageId: image.image_id,
      });
      await refetchRoomImages();
      toast.success("Đã xóa ảnh phòng");
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Không thể xóa ảnh phòng");
    }
  }

  async function uploadPendingImages(roomId: number, hasExistingPrimary: boolean) {
    if (pendingImages.length === 0) return;

    const selectedPrimaryId =
      pendingPrimaryId ??
      (!hasExistingPrimary && pendingImages.length > 0 ? pendingImages[0].id : null);
    const orderedUploads = [...pendingImages].sort((left, right) => {
      if (left.id === selectedPrimaryId) return -1;
      if (right.id === selectedPrimaryId) return 1;
      return 0;
    });

    for (const image of orderedUploads) {
      const shouldBePrimary =
        image.id === selectedPrimaryId &&
        (!hasExistingPrimary || selectedPrimaryId !== null);
      const response = await uploadImageMutation.mutateAsync({
        roomId,
        file: image.file,
        isPrimary: shouldBePrimary,
      });
      const currentImages = response.data.data as RoomImageResponse[];
      hasExistingPrimary = hasExistingPrimary || shouldBePrimary || currentImages.some((item) => item.is_primary);
    }

    if (editingRoom) {
      await refetchRoomImages();
    }
    clearPendingImages(pendingImages);
  }

  async function handleFormSubmit(values: RoomFormValues) {
    const payload = {
      room_number: values.room_number.trim(),
      price: Number(values.price),
      ...(values.area?.trim() ? { area: Number(values.area) } : {}),
      ...(values.description?.trim() ? { description: values.description.trim() } : {}),
    };

    try {
      const room = editingRoom
        ? await onSubmit({ id: editingRoom.room_id, data: payload })
        : await onSubmit(payload as RoomCreate);

      await uploadPendingImages(
        room.room_id,
        existingImages.some((image) => image.is_primary),
      );

      toast.success(editingRoom ? "Cập nhật phòng thành công" : "Tạo phòng thành công");
      onOpenChange(false);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Không thể lưu phòng");
    }
  }

  function handleDialogOpenChange(nextOpen: boolean) {
    if (!nextOpen) {
      clearPendingImages();
    }
    onOpenChange(nextOpen);
  }

  return (
    <Dialog open={open} onOpenChange={handleDialogOpenChange}>
      <DialogContent className="rounded-2xl max-h-[92vh] overflow-y-auto sm:max-w-[820px]">
        <DialogHeader>
          <DialogTitle>
            {editingRoom ? "Chỉnh sửa phòng" : "Thêm phòng mới"}
          </DialogTitle>
        </DialogHeader>

        <Form {...form}>
          <form onSubmit={form.handleSubmit(handleFormSubmit)} className="space-y-5">
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              <FormField
                control={form.control}
                name="room_number"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel className="text-[13px] font-semibold">Số phòng</FormLabel>
                    <FormControl>
                      <Input placeholder="VD: P101" {...field} className="rounded-xl h-12 text-[15px] border-2" />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="price"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel className="text-[13px] font-semibold">Giá thuê (VNĐ)</FormLabel>
                    <FormControl>
                      <Input type="number" min={0} placeholder="3000000" {...field} className="rounded-xl h-12 text-[15px] border-2" />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="area"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel className="text-[13px] font-semibold">Diện tích (m²)</FormLabel>
                    <FormControl>
                      <Input type="number" min={0} placeholder="25" {...field} className="rounded-xl h-12 text-[15px] border-2" />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <div className="rounded-xl border bg-muted/30 px-4 py-3 text-sm text-muted-foreground">
                Địa chỉ phòng đã được loại khỏi room entity. Thông tin vị trí pháp lý sẽ lấy từ hồ sơ chủ trọ và cấu hình nhà trọ.
              </div>

              <FormField
                control={form.control}
                name="description"
                render={({ field }) => (
                  <FormItem className="md:col-span-2">
                    <FormLabel className="text-[13px] font-semibold">Mô tả</FormLabel>
                    <FormControl>
                      <Textarea
                        placeholder="Mô tả ngắn về phòng, nội thất, hướng cửa, ban công..."
                        className="rounded-xl text-[15px] border-2 min-h-[96px]"
                        {...field}
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </div>

            <div className="space-y-4 rounded-xl border bg-muted/20 p-4">
              <div className="space-y-1">
                <p className="text-sm font-semibold">Ảnh minh họa phòng</p>
                <p className="text-sm text-muted-foreground">
                  Bạn có thể thêm một hoặc nhiều ảnh. Luôn phải có đúng một ảnh chính để hiển thị mặc định.
                </p>
              </div>

              {existingImages.length > 0 ? (
                <div className="space-y-3">
                  <p className="text-sm font-medium">Ảnh hiện có</p>
                  <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
                    {existingImages.map((image) => (
                      <ExistingImageCard
                        key={image.image_id}
                        image={image}
                        onSetPrimary={() => void handleSetPrimaryImage(image)}
                        onDelete={() => void handleDeleteImage(image)}
                        disabled={isBusy}
                      />
                    ))}
                  </div>
                </div>
              ) : null}

              <div className="space-y-3">
                <div className="flex flex-wrap items-center gap-3">
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() =>
                      document.getElementById("room-image-input")?.click()
                    }
                    disabled={isBusy}
                   className="rounded-xl h-11 text-[15px] font-semibold btn-press">
                    <ImagePlus className="mr-2 h-4 w-4" />
                    Chọn ảnh
                  </Button>
                  <input
                    id="room-image-input"
                    type="file"
                    accept="image/*"
                    multiple
                    className="hidden"
                    onChange={(event) => appendPendingFiles(event.target.files)}
                  />
                  <p className="text-sm text-muted-foreground">
                    Ảnh được tải lên sau khi lưu phòng thành công.
                  </p>
                </div>

                {pendingImages.length > 0 ? (
                  <div className="space-y-3">
                    <p className="text-sm font-medium">Ảnh sẽ tải lên</p>
                    <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
                      {pendingImages.map((image) => (
                        <PendingImageCard
                          key={image.id}
                          image={image}
                          isPrimary={pendingPrimaryId === image.id}
                          onSetPrimary={() => setPendingPrimaryId(image.id)}
                          onRemove={() => removePendingImage(image.id)}
                          disabled={isBusy}
                        />
                      ))}
                    </div>
                  </div>
                ) : null}
              </div>
            </div>

            <DialogFooter>
              <Button
                type="button"
                variant="outline"
                onClick={() => onOpenChange(false)}
                disabled={isBusy}
               className="rounded-xl h-11 text-[15px] font-semibold btn-press">
                Hủy
              </Button>
              <Button type="submit" disabled={isBusy} className="rounded-xl h-11 text-[15px] font-semibold btn-press">
                {isBusy
                  ? editingRoom
                    ? "Đang lưu..."
                    : "Đang tạo..."
                  : editingRoom
                    ? "Lưu thay đổi"
                    : "Tạo phòng"}
              </Button>
            </DialogFooter>
          </form>
        </Form>
      </DialogContent>
    </Dialog>
  );
}
