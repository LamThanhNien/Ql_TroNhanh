"""Register command kept only to explicitly reject self-registration."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.account import Account
from app.domain.exceptions import ForbiddenError


@dataclass
class RegisterCommand:
    username: str
    password: str
    full_name: str
    phone: str | None = None
    email: str | None = None
    cccd: str | None = None


class RegisterHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: RegisterCommand) -> Account:
        raise ForbiddenError("Tính năng đăng ký đã bị vô hiệu hóa")
