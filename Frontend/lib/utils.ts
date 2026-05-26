import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatCurrency(amount: number): string {
  return new Intl.NumberFormat("vi-VN", {
    style: "currency",
    currency: "VND",
  }).format(amount);
}

function parseDate(date: string | Date): Date {
  if (date instanceof Date) return date;
  // Normalize Python datetime strings that use a space separator instead of "T".
  return new Date(date.replace(" ", "T"));
}

export function formatDate(date: string | Date | null | undefined): string {
  if (!date) return "-";
  const d = parseDate(date);
  if (isNaN(d.getTime())) return "-";
  return new Intl.DateTimeFormat("vi-VN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).format(d);
}

export function formatDateTime(date: string | Date | null | undefined): string {
  if (!date) return "-";
  const d = parseDate(date);
  if (isNaN(d.getTime())) return "-";
  return new Intl.DateTimeFormat("vi-VN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  }).format(d);
}

export function getRoleName(role: number | string | null | undefined): string {
  const normalizedRole =
    typeof role === "number" ? role : Number.parseInt(String(role), 10);

  switch (normalizedRole) {
    case 0:
      return "Quản trị viên";
    case 1:
      return "Chủ trọ";
    case 2:
      return "Khách thuê";
    default:
      return "Không xác định";
  }
}

export function getRoomStatusName(status: number): string {
  switch (status) {
    case 0:
      return "Trống";
    case 1:
      return "Đang thuê";
    case 2:
      return "Đang sửa";
    default:
      return "Không xác định";
  }
}

export function getContractStatusName(status: number): string {
  switch (status) {
    case 0:
      return "Đang hiệu lực";
    case 1:
      return "Đã kết thúc";
    case 2:
      return "Đã hủy";
    default:
      return "Không xác định";
  }
}

export function getRequestStatusName(status: number): string {
  switch (status) {
    case 0:
      return "Chờ xử lý";
    case 1:
      return "Đang xử lý";
    case 2:
      return "Hoàn thành";
    case 3:
      return "Từ chối";
    default:
      return "Không xác định";
  }
}
