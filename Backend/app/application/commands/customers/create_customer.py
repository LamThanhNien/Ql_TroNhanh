"""Create customer command + handler (auto-creates tenant account + optional contract)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.account import Account
from app.domain.entities.contract import Contract
from app.domain.entities.customer import Customer
from app.domain.exceptions import ConflictError, DomainError, NotFoundError
from app.utils.security import hash_password


@dataclass
class AutoContractData:
    room_id: int
    start_date: date
    end_date: date
    deposit: float = 0


@dataclass
class CreateCustomerCommand:
    full_name: str
    phone: str | None = None
    email: str | None = None
    cccd: str | None = None
    address: str | None = None
    date_of_birth: str | None = None
    gender: str | None = None
    place_of_origin: str | None = None
    permanent_address: str | None = None
    auto_contract: AutoContractData | None = None
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


@dataclass
class CreateCustomerResult:
    customer: Customer
    account_id: int | None = None
    username: str | None = None
    generated_password: str | None = None
    contract_id: int | None = None
    room_id: int | None = None
    room_number: str | None = None


class CreateCustomerHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: CreateCustomerCommand) -> CreateCustomerResult:
        if not cmd.phone:
            raise DomainError("Cần có số điện thoại để tạo tài khoản khách thuê")

        username = cmd.phone
        existing = await self.uow.accounts.find_by_username(username)
        if existing:
            raise ConflictError("Số điện thoại đã được dùng làm tài khoản")

        if cmd.cccd:
            existing_cccd = await self.uow.accounts.find_by_cccd(cmd.cccd)
            if existing_cccd:
                raise ConflictError("CCCD đã tồn tại")

        password = username
        account = Account(
            account_id=None,
            username=username,
            password=hash_password(password),
            full_name=cmd.full_name,
            role=Account.ROLE_TENANT,
            status=Account.STATUS_ACTIVE,
            phone=cmd.phone,
            email=cmd.email,
            cccd=cmd.cccd,
            must_change_password=1,
        )
        saved_account = await self.uow.accounts.add(account)

        resolved_permanent_address = cmd.permanent_address or cmd.address
        customer = Customer(
            customer_id=None,
            full_name=cmd.full_name,
            phone=cmd.phone,
            email=cmd.email,
            cccd=cmd.cccd,
            date_of_birth=cmd.date_of_birth,
            gender=cmd.gender,
            place_of_origin=cmd.place_of_origin,
            address=resolved_permanent_address,
            permanent_address=resolved_permanent_address,
            account_id=saved_account.account_id,
        )
        saved_customer = await self.uow.customers.add(customer)

        result = CreateCustomerResult(
            customer=saved_customer,
            account_id=saved_account.account_id,
            username=username,
            generated_password=password,
        )

        if cmd.auto_contract:
            ac = cmd.auto_contract
            room = await self.uow.rooms.get(ac.room_id)
            if not room:
                raise NotFoundError("Room", ac.room_id)
            if not room.is_available():
                raise DomainError("Phòng không trống")

            contract = Contract(
                contract_id=None,
                customer_id=saved_customer.customer_id,
                room_id=ac.room_id,
                start_date=ac.start_date,
                end_date=ac.end_date,
                deposit=ac.deposit,
                status=Contract.STATUS_DRAFT,
            )
            saved_contract = await self.uow.contracts.add(contract)

            # Note: room.mark_rented() removed — room transitions to Rented only
            # after both parties OTP-verify the signature (see verify_signature.py).
            # Previously this set Rented immediately on Draft, bypassing the sign flow.

            result.contract_id = saved_contract.contract_id
            result.room_id = ac.room_id
            result.room_number = room.room_number

        await AuditLogger(self.uow).log(
            action="CREATE_CUSTOMER",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="customer", target_id=saved_customer.customer_id,
            description=f"Tạo khách thuê '{cmd.full_name}' (SĐT {cmd.phone})"
                        + (f", phòng {result.room_number}" if result.room_number else ""),
        )
        await self.uow.commit()
        return result
