"""Account CRUD commands + handlers."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.account import Account
from app.domain.entities.landlord_profile import LandlordProfile
from app.domain.exceptions import ConflictError, NotFoundError
from app.utils.security import hash_password

LANDLORD_VIA_ADMIN_ENDPOINT_MESSAGE = (
    "Tài khoản chủ trọ phải được tạo qua POST /admin/landlords (cần MST + địa chỉ nhà trọ)"
)


@dataclass
class CreateAccountCommand:
    username: str
    password: str
    full_name: str
    role: int
    phone: str | None = None
    email: str | None = None
    cccd: str | None = None
    date_of_birth: str | None = None
    gender: str | None = None
    place_of_origin: str | None = None
    permanent_address: str | None = None
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class CreateAccountHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def _sync_landlord_profile(
        self,
        account: Account,
        *,
        date_of_birth: str | None = None,
        gender: str | None = None,
        place_of_origin: str | None = None,
        permanent_address: str | None = None,
    ) -> None:
        await self.uow.landlord_profile.upsert(LandlordProfile(
            id=None,
            full_name=account.full_name,
            phone=account.phone,
            email=account.email,
            cccd=account.cccd,
            date_of_birth=date_of_birth,
            gender=gender,
            place_of_origin=place_of_origin,
            address=permanent_address if permanent_address is not None else None,
            permanent_address=permanent_address,
        ))

    async def handle(self, cmd: CreateAccountCommand) -> Account:
        existing = await self.uow.accounts.find_by_username(cmd.username)
        if existing:
            raise ConflictError(f"Tên đăng nhập '{cmd.username}' đã tồn tại")
        if cmd.role == Account.ROLE_LANDLORD:
            raise ConflictError(LANDLORD_VIA_ADMIN_ENDPOINT_MESSAGE)
        account = Account(
            account_id=None,
            username=cmd.username,
            password=hash_password(cmd.password),
            full_name=cmd.full_name,
            role=cmd.role,
            phone=cmd.phone,
            email=cmd.email,
            cccd=cmd.cccd,
            must_change_password=0 if cmd.role == Account.ROLE_LANDLORD else 1,
        )
        saved = await self.uow.accounts.add(account)
        if saved.role == Account.ROLE_LANDLORD:
            try:
                await self._sync_landlord_profile(
                    saved,
                    date_of_birth=cmd.date_of_birth,
                    gender=cmd.gender,
                    place_of_origin=cmd.place_of_origin,
                    permanent_address=cmd.permanent_address,
                )
            except Exception as exc:
                logging.getLogger(__name__).warning("LandlordProfile sync failed: %s", exc)
        await AuditLogger(self.uow).log(
            action="CREATE_ACCOUNT",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="account", target_id=saved.account_id,
            description=f"Tạo tài khoản '{saved.username}' (vai trò {saved.role})",
        )
        await self.uow.commit()
        return saved


@dataclass
class UpdateAccountCommand:
    account_id: int
    full_name: str | None = None
    phone: str | None = None
    email: str | None = None
    cccd: str | None = None
    role: int | None = None
    date_of_birth: str | None = None
    gender: str | None = None
    place_of_origin: str | None = None
    permanent_address: str | None = None
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class UpdateAccountHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def _sync_landlord_profile(
        self,
        account: Account,
        *,
        date_of_birth: str | None = None,
        gender: str | None = None,
        place_of_origin: str | None = None,
        permanent_address: str | None = None,
    ) -> None:
        await self.uow.landlord_profile.upsert(LandlordProfile(
            id=None,
            full_name=account.full_name,
            phone=account.phone,
            email=account.email,
            cccd=account.cccd,
            date_of_birth=date_of_birth,
            gender=gender,
            place_of_origin=place_of_origin,
            address=permanent_address if permanent_address is not None else None,
            permanent_address=permanent_address,
        ))

    async def handle(self, cmd: UpdateAccountCommand) -> Account:
        account = await self.uow.accounts.get(cmd.account_id)
        if not account:
            raise NotFoundError("Account", cmd.account_id)
        if cmd.full_name is not None:
            account.full_name = cmd.full_name
        if cmd.phone is not None:
            account.phone = cmd.phone
        if cmd.email is not None:
            account.email = cmd.email
        if cmd.cccd is not None:
            account.cccd = cmd.cccd
        if cmd.role is not None:
            if cmd.role == Account.ROLE_LANDLORD and account.role != Account.ROLE_LANDLORD:
                raise ConflictError(LANDLORD_VIA_ADMIN_ENDPOINT_MESSAGE)
            account.role = cmd.role
        if account.role == Account.ROLE_LANDLORD:
            try:
                await self._sync_landlord_profile(
                    account,
                    date_of_birth=cmd.date_of_birth,
                    gender=cmd.gender,
                    place_of_origin=cmd.place_of_origin,
                    permanent_address=cmd.permanent_address,
                )
            except Exception as exc:
                logging.getLogger(__name__).warning("LandlordProfile sync failed: %s", exc)
        saved = await self.uow.accounts.update(account)
        await AuditLogger(self.uow).log(
            action="UPDATE_ACCOUNT",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="account", target_id=saved.account_id,
            description=f"Cập nhật tài khoản '{saved.username}'",
        )
        await self.uow.commit()
        return saved


@dataclass
class UpdateAccountStatusCommand:
    account_id: int
    status: int
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class UpdateAccountStatusHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: UpdateAccountStatusCommand) -> Account:
        account = await self.uow.accounts.get(cmd.account_id)
        if not account:
            raise NotFoundError("Account", cmd.account_id)
        if cmd.status == Account.STATUS_LOCKED:
            account.lock()
        else:
            account.unlock()
        saved = await self.uow.accounts.update(account)
        await AuditLogger(self.uow).log(
            action="UPDATE_ACCOUNT_STATUS",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="account", target_id=saved.account_id,
            description=f"{'Khóa' if cmd.status == Account.STATUS_LOCKED else 'Mở khóa'} tài khoản '{saved.username}'",
        )
        await self.uow.commit()
        return saved
