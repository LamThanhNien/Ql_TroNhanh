import { api } from "@/lib/api";
import type { APIResponse } from "@/features/shared/types";

export const landlordCertificateApi = {
  get: () => api.get<APIResponse>("/landlord/certificate"),
  upload: (file: File, password: string) => {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("password", password);
    return api.post<APIResponse>("/landlord/certificate", fd, {
      headers: { "Content-Type": "multipart/form-data" },
    });
  },
  delete: () => api.delete<APIResponse>("/landlord/certificate"),
};
