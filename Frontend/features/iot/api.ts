import { api } from "@/lib/api";
import type { APIResponse } from "@/features/shared/types";
import type { IotAssignRequest, IotAutoFillRequest } from "./types";

export const iotApi = {
  listDevices: () => api.get<APIResponse>("/iot/devices"),
  getDevice: (deviceId: string) => api.get<APIResponse>(`/iot/devices/${deviceId}`),
  getDeviceHistory: (deviceId: string, params?: Record<string, unknown>) =>
    api.get<APIResponse>(`/iot/devices/${deviceId}/history`, { params }),
  getDeviceAlerts: (deviceId: string) =>
    api.get<APIResponse>(`/iot/devices/${deviceId}/alerts`),
  assignDevice: (data: IotAssignRequest) =>
    api.post<APIResponse>("/iot/devices/assign", data),
  unassignDevice: (deviceId: string) =>
    api.delete<APIResponse>(`/iot/devices/${deviceId}/assign`),
  toggleService: (deviceId: string, enabled: boolean) =>
    api.patch<APIResponse>(`/iot/devices/${deviceId}/service`, { enabled }),
  getCumulative: () => api.get<APIResponse>("/iot/cumulative"),
  getCumulativeDevice: (deviceId: string) =>
    api.get<APIResponse>(`/iot/cumulative/${deviceId}`),
  getAggregation: (params?: Record<string, unknown>) =>
    api.get<APIResponse>("/iot/aggregation", { params }),
  healthCheck: () => api.get<APIResponse>("/iot/health"),
  autoFill: (data: IotAutoFillRequest) =>
    api.post<APIResponse>("/iot/auto-fill", data),
  listMappings: () => api.get<APIResponse>("/iot/mappings"),
  otaDeploy: (deviceId: string) =>
    api.post<APIResponse>(`/iot/devices/${deviceId}/ota/deploy`),
  otaRollback: (deviceId: string) =>
    api.post<APIResponse>(`/iot/devices/${deviceId}/ota/rollback`),
  otaResetStatus: (deviceId: string) =>
    api.post<APIResponse>(`/iot/devices/${deviceId}/ota/reset-status`),
  otaListDeployments: (deviceId: string) =>
    api.get<APIResponse>(`/iot/devices/${deviceId}/ota/deployments`),
  otaDeploymentStatus: (deploymentId: string) =>
    api.get<APIResponse>(`/iot/ota/deployments/${deploymentId}`),
  getAssignmentStatus: () => api.get<APIResponse>("/iot/assignment-status"),
};
