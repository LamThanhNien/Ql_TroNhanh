const SUBJECT_LABELS: Record<string, string> = {
  ACCOUNT: "tài khoản",
  ACCOUNT_STATUS: "trạng thái tài khoản",
  BILL: "hóa đơn",
  BILLS: "hóa đơn",
  BILL_NOTIFICATION: "thông báo hóa đơn",
  CONFIG: "cài đặt hệ thống",
  CONTRACT: "hợp đồng",
  CUSTOMER: "khách thuê",
  IOT_DEVICE: "thiết bị IoT",
  IOT_DEVICE_MAP: "gán thiết bị IoT",
  LANDLORD_PROFILE: "hồ sơ chủ trọ",
  NOTIFICATION: "thông báo",
  OTP: "mã OTP",
  PASSWORD: "mật khẩu",
  PAYMENT: "thanh toán",
  PROFILE: "hồ sơ",
  REQUEST: "yêu cầu",
  REQUEST_STATUS: "trạng thái yêu cầu",
  ROOM: "phòng",
  ROOM_STATUS: "trạng thái phòng",
  SERVICE: "dịch vụ",
  SIGNATURE: "chữ ký",
  USER: "người dùng",
  UTILITY: "điện nước",
  UTILITY_READING: "chỉ số điện nước",
  RESIDENCE_DECLARATION: "tờ khai cư trú",
  RESIDENCE_OCCUPANT: "người trong tờ khai",
  READINGS: "chỉ số điện nước",
};

function titleCase(value: string): string {
  return value
    .split(" ")
    .filter(Boolean)
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

function humanizeCode(code: string): string {
  return titleCase(code.toLowerCase().replaceAll("_", " "));
}

function getSubjectLabel(code: string): string {
  return SUBJECT_LABELS[code] ?? humanizeCode(code).toLowerCase();
}

const VERB_MAP: Record<string, string> = {
  CREATE: "Tạo",
  UPDATE: "Cập nhật",
  DELETE: "Xóa",
  SIGN: "Ký",
  VERIFY: "Xác thực",
  CONFIRM: "Xác nhận",
  CANCEL: "Hủy",
  TERMINATE: "Kết thúc",
  RENEW: "Gia hạn",
  SEND: "Gửi",
  BROADCAST: "Phát thông báo",
  GENERATE: "Sinh hàng loạt",
  ASSIGN: "Gán",
  UNASSIGN: "Hủy gán",
  SUBMIT: "Hoàn tất",
  ADD: "Thêm",
  MARK: "Đánh dấu",
};

const SPECIAL_LABELS: Record<string, string> = {
  LOGIN: "Đăng nhập",
  LOGIN_SUCCESS: "Đăng nhập thành công",
  LOGIN_FAIL: "Đăng nhập thất bại",
  LOGOUT: "Đăng xuất",
  CHANGE_PASSWORD: "Đổi mật khẩu",
  SEPAY_RECONCILE: "Đối soát SePay",
  AUTO_FILL_READINGS: "Tự động điền chỉ số IoT",
  BULK_CREATE_UTILITY_READINGS: "Nhập chỉ số hàng loạt",
};

export function formatLogAction(action?: string | null): string {
  const code = action?.trim().toUpperCase();
  if (!code) return "Không xác định";

  if (SPECIAL_LABELS[code]) return SPECIAL_LABELS[code];

  // Match VERB_SUBJECT — verb keys joined as alternation
  const verbs = Object.keys(VERB_MAP).join("|");
  const re = new RegExp(`^(${verbs})_(.+)$`);
  const match = code.match(re);
  if (match) {
    const [, verbCode, subjectCode] = match;
    return `${VERB_MAP[verbCode]} ${getSubjectLabel(subjectCode)}`;
  }

  return humanizeCode(code);
}

export function formatLogTargetType(targetType?: string | null): string {
  const code = targetType?.trim().toUpperCase();
  if (!code) return "Không xác định";
  return titleCase(getSubjectLabel(code));
}

export function formatLogActor(username?: string | null): string {
  return username?.trim() || "Hệ thống";
}

/** Color class (Tailwind) for action badge. */
export function logActionColor(action?: string | null): string {
  const code = action?.trim().toUpperCase() ?? "";
  if (code === "LOGIN_SUCCESS") return "bg-cyan-100 text-cyan-800";
  if (code === "LOGIN_FAIL") return "bg-red-100 text-red-800";
  if (code === "CHANGE_PASSWORD") return "bg-yellow-100 text-yellow-800";
  if (code === "SEPAY_RECONCILE") return "bg-teal-100 text-teal-800";
  if (code === "AUTO_FILL_READINGS" || code === "BULK_CREATE_UTILITY_READINGS")
    return "bg-amber-100 text-amber-800";

  if (code.startsWith("CREATE_") || code.startsWith("ADD_"))
    return "bg-green-100 text-green-800";
  if (code.startsWith("UPDATE_") || code.startsWith("MARK_"))
    return "bg-blue-100 text-blue-800";
  if (code.startsWith("DELETE_") || code === "DELETE")
    return "bg-red-100 text-red-800";
  if (code.startsWith("SIGN_") || code.startsWith("VERIFY_"))
    return "bg-purple-100 text-purple-800";
  if (code.startsWith("TERMINATE_") || code.startsWith("CANCEL_"))
    return "bg-orange-100 text-orange-800";
  if (code.startsWith("RENEW_")) return "bg-indigo-100 text-indigo-800";
  if (code.startsWith("CONFIRM_")) return "bg-teal-100 text-teal-800";
  if (code.startsWith("GENERATE_")) return "bg-amber-100 text-amber-800";
  if (code.startsWith("SEND_") || code.startsWith("SUBMIT_"))
    return "bg-sky-100 text-sky-800";
  if (code.startsWith("ASSIGN_") || code.startsWith("UNASSIGN_"))
    return "bg-slate-100 text-slate-800";
  if (code.startsWith("BROADCAST_")) return "bg-violet-100 text-violet-800";
  if (code === "UPDATE_CONFIG" || code === "UPDATE_LANDLORD_PROFILE")
    return "bg-blue-100 text-blue-800";

  return "bg-gray-100 text-gray-800";
}

/** Map target_type → frontend route prefix (without /). Null = no link. */
export function logTargetHref(
  targetType?: string | null,
  targetId?: number | null,
): string | null {
  if (!targetType || !targetId) return null;
  const map: Record<string, string> = {
    contract: "/contracts",
    bill: "/bills",
    payment: "/payments",
    customer: "/customers",
    room: "/rooms",
    account: "/accounts",
    service: "/services",
    request: "/requests",
    notification: "/notifications",
    residence_declaration: "/residence",
  };
  const prefix = map[targetType.toLowerCase()];
  return prefix ? `${prefix}/${targetId}` : null;
}
