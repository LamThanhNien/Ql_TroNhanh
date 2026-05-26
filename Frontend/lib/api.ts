import axios, { AxiosError, InternalAxiosRequestConfig } from "axios";
import { APIResponse } from "@/types";

const BASE_URL = "/api/v1";
let accessToken: string | null = null;

const FIELD_LABELS: Record<string, string> = {
  page: "trang",
  page_size: "số lượng mỗi trang",
  username: "tên đăng nhập",
  password: "mật khẩu",
  old_password: "mật khẩu hiện tại",
  new_password: "mật khẩu mới",
  confirm_new_password: "xác nhận mật khẩu mới",
  full_name: "họ tên",
  phone: "số điện thoại",
  email: "email",
  cccd: "CCCD",
  room_id: "phòng",
  room_number: "số phòng",
  customer_id: "khách thuê",
  contract_id: "hợp đồng",
  bill_id: "hóa đơn",
  payment_id: "thanh toán",
  request_id: "yêu cầu",
  record_id: "bản ghi",
  start_date: "ngày bắt đầu",
  end_date: "ngày kết thúc",
  due_date: "hạn thanh toán",
  month: "tháng",
  year: "năm",
  status: "trạng thái",
  content: "nội dung",
  response: "phản hồi",
  amount_paid: "số tiền thanh toán",
  payment_method: "phương thức thanh toán",
  deposit: "tiền đặt cọc",
  signature_image: "ảnh chữ ký",
  otp_code: "mã OTP",
};

const ENTITY_LABELS: Record<string, string> = {
  Account: "tài khoản",
  Bill: "hóa đơn",
  Contract: "hợp đồng",
  Customer: "khách thuê",
  IotDeviceMap: "gán thiết bị IoT",
  Notification: "thông báo",
  Payment: "thanh toán",
  Request: "yêu cầu",
  Resource: "dữ liệu",
  Room: "phòng",
  Service: "dịch vụ",
  UtilityReading: "chỉ số điện nước",
};

const EXACT_ERROR_TRANSLATIONS: Record<string, string> = {
  "A domain error occurred": "Đã xảy ra lỗi nghiệp vụ. Vui lòng kiểm tra lại dữ liệu.",
  Conflict: "Dữ liệu đang xung đột. Vui lòng kiểm tra lại.",
  Forbidden: "Bạn không có quyền truy cập chức năng này.",
  "Not authorized": "Bạn không có quyền thực hiện thao tác này.",
  "Validation error": "Dữ liệu không hợp lệ.",
  "end_date must be after start_date": "Ngày kết thúc phải sau ngày bắt đầu.",
  "Can only terminate active contracts": "Chỉ có thể kết thúc hợp đồng đang hiệu lực.",
  "Contract is already ended or cancelled": "Hợp đồng đã kết thúc hoặc đã bị hủy.",
  "Can only renew active contracts": "Chỉ có thể gia hạn hợp đồng đang hiệu lực.",
  "New end date must be after current end date": "Ngày kết thúc mới phải sau ngày kết thúc hiện tại.",
  "Contract must be in Draft status for landlord to sign": "Hợp đồng phải ở trạng thái nháp để chủ trọ ký.",
  "Landlord must sign before tenant": "Chủ trọ phải ký trước khách thuê.",
  "Invalid signer role": "Vai trò ký hợp đồng không hợp lệ.",
  "Can only start processing pending requests": "Chỉ có thể bắt đầu xử lý yêu cầu đang chờ.",
  "Request already completed": "Yêu cầu này đã hoàn thành.",
  "Payment already confirmed": "Thanh toán này đã được xác nhận.",
  "Cannot cancel a confirmed payment": "Không thể hủy thanh toán đã được xác nhận.",
  "Money amount cannot be negative": "Số tiền không được âm.",
  "Signature image data cannot be empty": "Ảnh chữ ký không được để trống.",
  "Signature image exceeds 500KB limit": "Ảnh chữ ký vượt quá giới hạn 500KB.",
  "SECRET_KEY must be at least 32 characters":
    "Cấu hình hệ thống chưa hợp lệ. Thiếu khóa bảo mật đủ mạnh.",
  "SECRET_KEY must not use a default/demo value":
    "Cấu hình hệ thống chưa hợp lệ. Khóa bảo mật đang dùng giá trị mặc định.",
  "Ignored non-incoming transfer": "Đã bỏ qua giao dịch không phải tiền vào.",
  "No content to match": "Không có nội dung chuyển khoản để đối chiếu.",
  "Content does not match payment pattern": "Nội dung chuyển khoản không đúng định dạng đối chiếu.",
  "No active contract for room": "Không tìm thấy hợp đồng đang hiệu lực cho phòng này.",
  "No unpaid bill found for that period": "Không tìm thấy hóa đơn chưa thanh toán cho kỳ này.",
};

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function translateFieldPath(path: string): string {
  return path
    .split(".")
    .map((part) => FIELD_LABELS[part] ?? part)
    .join(" ");
}

function formatValidationDetail(detail: unknown): string | null {
  if (!Array.isArray(detail)) return null;

  const messages = detail
    .map((item) => {
      if (!isRecord(item) || typeof item.msg !== "string") return null;

      const loc = Array.isArray(item.loc)
        ? item.loc
            .filter(
              (part): part is string | number =>
                typeof part === "string" || typeof part === "number"
            )
            .filter((part) => part !== "body")
            .join(".")
        : "";

      return loc ? `${translateFieldPath(loc)}: ${item.msg}` : item.msg;
    })
    .filter((item): item is string => Boolean(item));

  return messages.length > 0 ? messages.join("; ") : null;
}

function translateEntityName(entity: string): string {
  return ENTITY_LABELS[entity.trim()] ?? entity.trim();
}

function translateBackendMessage(message: string): string {
  const normalized = message.trim();
  if (!normalized) return normalized;

  const exact = EXACT_ERROR_TRANSLATIONS[normalized];
  if (exact) return exact;

  let match = normalized.match(/^(.+?) with id '(.+)' not found$/i);
  if (match) {
    return `Không tìm thấy ${translateEntityName(match[1])} (ID: ${match[2]}).`;
  }

  match = normalized.match(/^(.+?) with ([^=]+)=(.+) not found$/i);
  if (match) {
    return `Không tìm thấy ${translateEntityName(match[1])} (${match[2]}: ${match[3]}).`;
  }

  match = normalized.match(/^Room (.+) not found$/i);
  if (match) {
    return `Không tìm thấy phòng ${match[1]}.`;
  }

  match = normalized.match(/^(.+?) not found$/i);
  if (match) {
    return `Không tìm thấy ${translateEntityName(match[1])}.`;
  }

  match = normalized.match(/^Invalid status: (.+)$/i);
  if (match) {
    return `Trạng thái không hợp lệ: ${match[1]}.`;
  }

  match = normalized.match(/^end \((.+)\) must be after start \((.+)\)$/i);
  if (match) {
    return `Thời gian kết thúc (${match[1]}) phải sau thời gian bắt đầu (${match[2]}).`;
  }

  match = normalized.match(/^Cannot operate on different currencies: (.+) vs (.+)$/i);
  if (match) {
    return `Không thể xử lý giữa hai đơn vị tiền tệ khác nhau: ${match[1]} và ${match[2]}.`;
  }

  if (/rate limit exceeded/i.test(normalized)) {
    return "Bạn thao tác quá nhanh. Vui lòng thử lại sau.";
  }

  return normalized;
}

function normalizeFallbackMessage(message?: string): string {
  const fallback = (message ?? "").trim();

  if (!fallback) return "Đã xảy ra lỗi. Vui lòng thử lại.";
  if (fallback === "Network Error") {
    return "Không thể kết nối tới máy chủ. Vui lòng thử lại.";
  }
  if (fallback === "Missing access token from refresh response") {
    return "Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.";
  }
  if (/^Request failed with status code \d+$/.test(fallback)) {
    return "Yêu cầu không thể thực hiện. Vui lòng thử lại.";
  }

  return translateBackendMessage(fallback);
}

function extractApiErrorMessage(payload: unknown, fallbackMessage?: string): string {
  if (typeof payload === "string" && payload.trim()) {
    return translateBackendMessage(payload.trim());
  }

  if (isRecord(payload)) {
    if (typeof payload.message === "string" && payload.message.trim()) {
      return translateBackendMessage(payload.message.trim());
    }

    if (typeof payload.error === "string" && payload.error.trim()) {
      return translateBackendMessage(payload.error.trim());
    }

    if (typeof payload.detail === "string" && payload.detail.trim()) {
      return translateBackendMessage(payload.detail.trim());
    }

    const validationMessage = formatValidationDetail(payload.detail);
    if (validationMessage) {
      return translateBackendMessage(validationMessage);
    }

    if (typeof payload.error_code === "string" && payload.error_code.trim()) {
      if (payload.error_code === "INTERNAL_ERROR") {
        return "Đã xảy ra lỗi hệ thống. Vui lòng thử lại sau.";
      }
      return "Yêu cầu không thể thực hiện. Vui lòng thử lại.";
    }
  }

  return normalizeFallbackMessage(fallbackMessage);
}

function hasFailedApiResponse(data: unknown): data is APIResponse<unknown> {
  return isRecord(data) && data.success === false;
}

export function setAccessToken(token: string | null) {
  accessToken = token;
}

export function getAccessToken(): string | null {
  return accessToken;
}

export const api = axios.create({
  baseURL: BASE_URL,
  withCredentials: true,
  headers: {
    "Content-Type": "application/json",
  },
});

api.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const token = getAccessToken();
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

api.interceptors.response.use(
  (response) => {
    if (hasFailedApiResponse(response.data)) {
      return Promise.reject(new Error(extractApiErrorMessage(response.data)));
    }
    return response;
  },
  async (error: AxiosError) => {
    const originalRequest = error.config as InternalAxiosRequestConfig & {
      _retry?: boolean;
    };
    const isRefreshCall = Boolean(originalRequest?.url?.includes("/auth/refresh"));

    if (error.response?.status === 429) {
      return Promise.reject(
        new Error("Bạn thao tác quá nhanh. Vui lòng thử lại sau."),
      );
    }

    if (
      error.response?.status === 401 &&
      originalRequest &&
      !originalRequest._retry &&
      !isRefreshCall
    ) {
      originalRequest._retry = true;

      try {
        const { data } = await api.post("/auth/refresh", {});
        const newAccessToken = data?.data?.access_token as string | undefined;
        if (!newAccessToken) {
          throw new Error("Missing access token from refresh response");
        }

        setAccessToken(newAccessToken);
        originalRequest.headers.Authorization = `Bearer ${newAccessToken}`;
        return api(originalRequest);
      } catch {
        setAccessToken(null);
        if (typeof window !== "undefined") {
          sessionStorage.removeItem("user");
          window.location.href = "/login";
        }
        return Promise.reject(
          new Error("Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.")
        );
      }
    }

    return Promise.reject(
      new Error(extractApiErrorMessage(error.response?.data, error.message))
    );
  }
);

export function extractApiResponse<T>(
  response: { data: APIResponse<unknown> }
): APIResponse<T> {
  if (!response.data.success) {
    throw new Error(extractApiErrorMessage(response.data, response.data.message));
  }
  return response.data as APIResponse<T>;
}

export function extractData<T>(response: { data: APIResponse<unknown> }): T {
  return extractApiResponse<T>(response).data as T;
}

export { authApi } from "@/features/auth/api";
export { roomsApi } from "@/features/rooms/api";
export { customersApi } from "@/features/customers/api";
export { contractsApi } from "@/features/contracts/api";
export { servicesApi } from "@/features/services/api";
export { utilitiesApi } from "@/features/utilities/api";
export { billsApi } from "@/features/bills/api";
export { paymentsApi } from "@/features/payments/api";
export { requestsApi } from "@/features/requests/api";
export { notificationsApi } from "@/features/notifications/api";
export { accountsApi } from "@/features/accounts/api";
export { configApi } from "@/features/config/api";
export { dashboardApi } from "@/features/dashboard/api";
export { tenantApi } from "@/features/tenant/api";
export { iotApi } from "@/features/iot/api";
