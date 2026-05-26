import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { iotApi } from "./api";
import type {
  IotDevice, IotDeviceDetail, IotCumulative, IotHistoryRecord,
  IotAggregation, IotMapping, IotAssignRequest, IotAutoFillRequest,
  IotAutoFillResult, OtaDeviceDeployments, OtaDeployment, IotAssignmentStatus,
} from "./types";

export function useIotDevices() {
  return useQuery({
    queryKey: ["iot-devices"],
    queryFn: async () => {
      const { data } = await iotApi.listDevices();
      return data.data as IotDevice[];
    },
  });
}

export function useIotDevice(deviceId: string) {
  return useQuery({
    queryKey: ["iot-devices", deviceId],
    queryFn: async () => {
      const { data } = await iotApi.getDevice(deviceId);
      return data.data as IotDeviceDetail;
    },
    enabled: !!deviceId,
  });
}

export function useIotDeviceHistory(deviceId: string, params?: Record<string, unknown>) {
  return useQuery({
    queryKey: ["iot-history", deviceId, params],
    queryFn: async () => {
      const { data } = await iotApi.getDeviceHistory(deviceId, params);
      return data.data as IotHistoryRecord[];
    },
    enabled: !!deviceId,
  });
}

export function useIotCumulative(options?: { refetchInterval?: number }) {
  return useQuery({
    queryKey: ["iot-cumulative"],
    queryFn: async () => {
      const { data } = await iotApi.getCumulative();
      return data.data as IotCumulative[];
    },
    refetchInterval: options?.refetchInterval,
  });
}

export function useIotAggregation(params?: Record<string, unknown>) {
  return useQuery({
    queryKey: ["iot-aggregation", params],
    queryFn: async () => {
      const { data } = await iotApi.getAggregation(params);
      return data.data as IotAggregation[];
    },
  });
}

export function useIotHealth() {
  return useQuery({
    queryKey: ["iot-health"],
    queryFn: async () => {
      const { data } = await iotApi.healthCheck();
      return data.data as Record<string, unknown>;
    },
    refetchInterval: 30000,
  });
}

export function useIotMappings() {
  return useQuery({
    queryKey: ["iot-mappings"],
    queryFn: async () => {
      const { data } = await iotApi.listMappings();
      return data.data as IotMapping[];
    },
    staleTime: 0,
    refetchOnMount: "always",
  });
}

export function useAssignDevice() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: IotAssignRequest) => iotApi.assignDevice(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["iot-devices"] });
      qc.invalidateQueries({ queryKey: ["iot-mappings"] });
    },
  });
}

export function useUnassignDevice() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (deviceId: string) => iotApi.unassignDevice(deviceId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["iot-devices"] });
      qc.invalidateQueries({ queryKey: ["iot-mappings"] });
    },
  });
}

export function useIotAutoFill() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: IotAutoFillRequest) => iotApi.autoFill(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["utilities"] });
      qc.invalidateQueries({ queryKey: ["iot-cumulative"] });
    },
  });
}

export function useToggleIotService() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ deviceId, enabled }: { deviceId: string; enabled: boolean }) =>
      iotApi.toggleService(deviceId, enabled),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["iot-devices"] });
      qc.invalidateQueries({ queryKey: ["iot-mappings"] });
    },
  });
}

export function useOtaDeploy() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (deviceId: string) => iotApi.otaDeploy(deviceId),
    onSuccess: (_data, deviceId) => {
      qc.invalidateQueries({ queryKey: ["iot-ota-deployments", deviceId] });
    },
  });
}

export function useOtaRollback() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (deviceId: string) => iotApi.otaRollback(deviceId),
    onSuccess: (_data, deviceId) => {
      qc.invalidateQueries({ queryKey: ["iot-ota-deployments", deviceId] });
    },
  });
}

export function useOtaResetStatus() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (deviceId: string) => iotApi.otaResetStatus(deviceId),
    onSuccess: (_data, deviceId) => {
      qc.invalidateQueries({ queryKey: ["iot-ota-deployments", deviceId] });
    },
  });
}

export function useOtaDeployments(deviceId: string, enabled = true) {
  return useQuery({
    queryKey: ["iot-ota-deployments", deviceId],
    queryFn: async () => {
      const { data } = await iotApi.otaListDeployments(deviceId);
      return data.data as OtaDeviceDeployments;
    },
    enabled: !!deviceId && enabled,
    refetchInterval: 5000,
  });
}

export function useOtaDeploymentStatus(deploymentId: string | null) {
  return useQuery({
    queryKey: ["iot-ota-deployment", deploymentId],
    queryFn: async () => {
      const { data } = await iotApi.otaDeploymentStatus(deploymentId as string);
      return data.data as OtaDeployment;
    },
    enabled: !!deploymentId,
    refetchInterval: 3000,
  });
}

export function useIotAssignmentStatus() {
  return useQuery({
    queryKey: ["iot", "assignment-status"],
    queryFn: async () => {
      const { data } = await iotApi.getAssignmentStatus();
      return data.data as IotAssignmentStatus;
    },
    staleTime: 30_000,
  });
}
