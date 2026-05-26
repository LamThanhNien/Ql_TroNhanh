from fastapi import Request
from fastapi.responses import JSONResponse

from app.utils.error_messages import normalize_backend_message


class AppException(Exception):
    def __init__(self, status_code: int, message: str, error_code: str):
        self.status_code = status_code
        self.message = message
        self.error_code = error_code


async def app_exception_handler(request: Request, exc: AppException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "message": normalize_backend_message(exc.message),
            "error_code": exc.error_code,
        },
    )


# Predefined exceptions
def not_found(resource: str = "Resource"):
    return AppException(404, f"{resource} không tìm thấy", "NOT_FOUND")


def unauthorized(message: str = "Chưa đăng nhập"):
    return AppException(401, message, "UNAUTHORIZED")


def forbidden():
    return AppException(403, "Không có quyền truy cập", "FORBIDDEN")


def bad_request(message: str, error_code: str = "VALIDATION_ERROR"):
    return AppException(400, message, error_code)
