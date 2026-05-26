"""Admin command: create a new landlord account + profile.

CQRS write side. Generates a temp password, returns it once (audit-logged
but never persisted in plaintext). Landlord must change on first login.
"""

from __future__ import annotations

import secrets
import string
from dataclasses import dataclass

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.account import Account
from app.domain.entities.landlord_profile import LandlordProfile
from app.domain.exceptions import ConflictError
from app.domain.value_objects.tenant_scope import ROLE_LANDLORD
from app.utils.security import hash_password


@dataclass
class CreateLandlordCommand:
    username: str
    full_name: str
    tax_code: str
    house_address: str
    phone: str | None
    email: str | None
    cccd: str | None
    actor_id: int | None
    actor_username: str | None
    actor_ip: str | None


@dataclass
class CreateLandlordResult:
    account_id: int
    username: str
    temp_password: str


def _generate_temp_password(length: int = 12) -> str:
    alphabet = string.ascii_letters + string.digits + "!@#$"
    while True:
        pwd = "".join(secrets.choice(alphabet) for _ in range(length))
        # Ensure at least one of each class
        if (any(c.islower() for c in pwd)
                and any(c.isupper() for c in pwd)
                and any(c.isdigit() for c in pwd)):
            return pwd


class CreateLandlordHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: CreateLandlordCommand) -> CreateLandlordResult:
        existing = await self.uow.accounts.find_by_username(cmd.username)
        if existing is not None:
            raise ConflictError(f"Username '{cmd.username}' đã tồn tại")

        temp_pw = _generate_temp_password()
        account = Account(
            account_id=None,
            username=cmd.username,
            password=hash_password(temp_pw),
            full_name=cmd.full_name,
            phone=cmd.phone,
            email=cmd.email,
            cccd=cmd.cccd,
            role=ROLE_LANDLORD,
            status=1,
            must_change_password=1,
        )
        saved = await self.uow.accounts.add(account)

        # Bypass tenant scope guard: admin is creating a fresh landlord
        # whose profile we seed directly via the model layer.
        from app.infrastructure.database.models.landlord_profile import (
            LandlordProfile as LandlordProfileModel,
        )
        profile_model = LandlordProfileModel(
            landlord_account_id=saved.account_id,
            full_name=cmd.full_name,
            phone=cmd.phone,
            email=cmd.email,
            house_address=cmd.house_address,
            tax_code=cmd.tax_code,
            invoice_form="1",
            invoice_symbol="1C26TQL",
        )
        # Access raw session through repository (acceptable here since this
        # is an admin bootstrap command, not normal tenant flow).
        session = self.uow.landlord_profile._session  # type: ignore[attr-defined]
        session.add(profile_model)
        await session.flush()

        await AuditLogger(self.uow).log(
            action="ADMIN_CREATE_LANDLORD",
            actor_id=cmd.actor_id,
            actor_username=cmd.actor_username,
            actor_ip=cmd.actor_ip,
            target_type="account",
            target_id=saved.account_id,
            description=f"Tạo chủ trọ {saved.username} (MST: {cmd.tax_code})",
        )
        await self.uow.commit()

        return CreateLandlordResult(
            account_id=saved.account_id,
            username=saved.username,
            temp_password=temp_pw,
        )
