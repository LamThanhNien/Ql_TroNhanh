"""Helpers to normalize backend/domain error messages into user-friendly Vietnamese."""

from __future__ import annotations

import re
from typing import Any


ENTITY_LABELS = {
    "Account": "tài khoản",
    "Bill": "hóa đơn",
    "Contract": "hợp đồng",
    "Customer": "khách thuê",
    "IotDeviceMap": "gán thiết bị IoT",
    "Notification": "thông báo",
    "Payment": "thanh toán",
    "Request": "yêu cầu",
    "Resource": "dữ liệu",
    "Room": "phòng",
    "Service": "dịch vụ",
    "UtilityReading": "chỉ số điện nước",
}

EXACT_ERROR_TRANSLATIONS = {
    "A domain error occurred": "Đã xảy ra lỗi nghiệp vụ. Vui lòng kiểm tra lại dữ liệu.",
    "Conflict": "Dữ liệu đang xung đột. Vui lòng kiểm tra lại.",
    "Forbidden": "Bạn không có quyền truy cập chức năng này.",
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
    "SECRET_KEY must be at least 32 characters": "Cấu hình hệ thống chưa hợp lệ. Thiếu khóa bảo mật đủ mạnh.",
    "SECRET_KEY must not use a default/demo value": "Cấu hình hệ thống chưa hợp lệ. Khóa bảo mật đang dùng giá trị mặc định.",
    "Ignored non-incoming transfer": "Đã bỏ qua giao dịch không phải tiền vào.",
    "No content to match": "Không có nội dung chuyển khoản để đối chiếu.",
    "Content does not match payment pattern": "Nội dung chuyển khoản không đúng định dạng đối chiếu.",
    "No active contract for room": "Không tìm thấy hợp đồng đang hiệu lực cho phòng này.",
    "No unpaid bill found for that period": "Không tìm thấy hóa đơn chưa thanh toán cho kỳ này.",
}


def translate_entity_name(entity: str) -> str:
    normalized = entity.strip()
    return ENTITY_LABELS.get(normalized, normalized.lower())


def normalize_backend_message(message: str | None) -> str:
    normalized = (message or "").strip()
    if not normalized:
        return "Yêu cầu không thể thực hiện. Vui lòng thử lại."

    exact = EXACT_ERROR_TRANSLATIONS.get(normalized)
    if exact:
        return exact

    match = re.match(r"^(.+?) with id ['\"](.+?)['\"] not found$", normalized, re.IGNORECASE)
    if match:
        return f"Không tìm thấy {translate_entity_name(match.group(1))} (ID: {match.group(2)})."

    match = re.match(r"^(.+?) with ([^=]+)=(.+) not found$", normalized, re.IGNORECASE)
    if match:
        field_name = match.group(2).strip()
        field_value = match.group(3).strip().strip("'\"")
        return f"Không tìm thấy {translate_entity_name(match.group(1))} ({field_name}: {field_value})."

    match = re.match(r"^Room (.+) not found$", normalized, re.IGNORECASE)
    if match:
        return f"Không tìm thấy phòng {match.group(1).strip()}."

    match = re.match(r"^(.+?) not found$", normalized, re.IGNORECASE)
    if match:
        return f"Không tìm thấy {translate_entity_name(match.group(1))}."

    match = re.match(r"^Invalid status: (.+)$", normalized, re.IGNORECASE)
    if match:
        return f"Trạng thái không hợp lệ: {match.group(1)}."

    match = re.match(r"^end \((.+)\) must be after start \((.+)\)$", normalized, re.IGNORECASE)
    if match:
        return f"Thời gian kết thúc ({match.group(1)}) phải sau thời gian bắt đầu ({match.group(2)})."

    match = re.match(r"^Cannot operate on different currencies: (.+) vs (.+)$", normalized, re.IGNORECASE)
    if match:
        return f"Không thể xử lý giữa hai đơn vị tiền tệ khác nhau: {match.group(1)} và {match.group(2)}."

    return normalized


def exception_to_user_message(exc: Exception) -> str:
    message = getattr(exc, "message", None)
    if isinstance(message, str) and message.strip():
        return normalize_backend_message(message)
    return normalize_backend_message(str(exc))


def normalize_http_exception_detail(detail: Any) -> Any:
    if isinstance(detail, str):
        return normalize_backend_message(detail)

    if isinstance(detail, dict):
        normalized = dict(detail)
        if isinstance(normalized.get("message"), str):
            normalized["message"] = normalize_backend_message(normalized["message"])
        if isinstance(normalized.get("detail"), str):
            normalized["detail"] = normalize_backend_message(normalized["detail"])
        return normalized

    return detail


def extract_user_message_from_detail(detail: Any) -> str:
    normalized_detail = normalize_http_exception_detail(detail)
    if isinstance(normalized_detail, str) and normalized_detail.strip():
        return normalized_detail

    if isinstance(normalized_detail, dict):
        if isinstance(normalized_detail.get("message"), str) and normalized_detail["message"].strip():
            return normalized_detail["message"]
        if isinstance(normalized_detail.get("detail"), str) and normalized_detail["detail"].strip():
            return normalized_detail["detail"]

    if isinstance(normalized_detail, list):
        return "Dữ liệu không hợp lệ. Vui lòng kiểm tra lại."

    return "Yêu cầu không thể thực hiện. Vui lòng thử lại."
