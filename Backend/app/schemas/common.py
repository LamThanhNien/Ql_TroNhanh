from pydantic import BaseModel
from typing import Any


class PaginationMeta(BaseModel):
    page: int
    page_size: int
    total_items: int
    total_pages: int


class APIResponse(BaseModel):
    success: bool = True
    message: str = "Thành công"
    data: Any = None
    pagination: PaginationMeta | None = None


class ErrorResponse(BaseModel):
    success: bool = False
    message: str
    error_code: str
