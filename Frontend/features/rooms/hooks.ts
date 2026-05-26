import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { roomsApi } from "./api";
import type { RoomImageResponse, RoomResponse } from "./types";

export function useRooms(params?: Record<string, unknown>) {
  return useQuery({
    queryKey: ["rooms", params],
    queryFn: async () => {
      const { data } = await roomsApi.list(params);
      return { items: data.data as RoomResponse[], pagination: data.pagination };
    },
  });
}

export interface RoomTenantEntry {
  contract_id: number;
  customer_id: number;
  full_name: string;
  phone: string | null;
  cccd: string | null;
  status: number;
}

export function useRoomTenants(roomId: number, options?: { enabled?: boolean }) {
  return useQuery({
    queryKey: ["room-tenants", roomId],
    queryFn: async () => {
      const { data } = await roomsApi.listTenants(roomId);
      return data.data as RoomTenantEntry[];
    },
    enabled: (options?.enabled ?? true) && !!roomId,
    staleTime: 30_000,
  });
}

export function useRoom(id: number) {
  return useQuery({
    queryKey: ["rooms", id],
    queryFn: async () => {
      const { data } = await roomsApi.get(id);
      return data.data as RoomResponse;
    },
    enabled: !!id,
  });
}

export function useCreateRoom() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: unknown) => roomsApi.create(data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["rooms"] }),
  });
}

export function useUpdateRoom() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: unknown }) => roomsApi.update(id, data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["rooms"] }),
  });
}

export function useDeleteRoom() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => roomsApi.delete(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["rooms"] }),
  });
}

export function useUpdateRoomStatus() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, status }: { id: number; status: number }) => roomsApi.updateStatus(id, status),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["rooms"] }),
  });
}

export function useRoomImages(roomId?: number) {
  return useQuery({
    queryKey: ["room-images", roomId],
    queryFn: async () => {
      const { data } = await roomsApi.listImages(roomId!);
      return data.data as RoomImageResponse[];
    },
    enabled: !!roomId,
  });
}

export function useUploadRoomImage() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      roomId,
      file,
      isPrimary,
    }: {
      roomId: number;
      file: File;
      isPrimary?: boolean;
    }) => roomsApi.uploadImage(roomId, file, isPrimary),
    onSuccess: (_data, variables) => {
      qc.invalidateQueries({ queryKey: ["rooms"] });
      qc.invalidateQueries({ queryKey: ["room-images", variables.roomId] });
    },
  });
}

export function useSetPrimaryRoomImage() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ roomId, imageId }: { roomId: number; imageId: number }) =>
      roomsApi.setPrimaryImage(roomId, imageId),
    onSuccess: (_data, variables) => {
      qc.invalidateQueries({ queryKey: ["rooms"] });
      qc.invalidateQueries({ queryKey: ["room-images", variables.roomId] });
    },
  });
}

export function useDeleteRoomImage() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ roomId, imageId }: { roomId: number; imageId: number }) =>
      roomsApi.deleteImage(roomId, imageId),
    onSuccess: (_data, variables) => {
      qc.invalidateQueries({ queryKey: ["rooms"] });
      qc.invalidateQueries({ queryKey: ["room-images", variables.roomId] });
    },
  });
}
