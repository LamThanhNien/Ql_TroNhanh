"""Commit onboarding session — atomically materialise wizard payload into all tables."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.account import Account
from app.domain.entities.bill import Bill
from app.domain.entities.contract import Contract
from app.domain.entities.customer import Customer
from app.domain.entities.onboarding_session import OnboardingSession
from app.domain.entities.payment import Payment
from app.domain.entities.room import Room
from app.domain.entities.utility_reading import UtilityReading
from app.domain.exceptions import ConflictError, DomainError, NotFoundError
from app.utils.security import hash_password


@dataclass
class CommitOnboardingSessionCommand:
    session_id: int
    landlord_account_id: int


class CommitOnboardingSessionHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: CommitOnboardingSessionCommand) -> OnboardingSession:
        session = await self.uow.onboarding_sessions.get(cmd.session_id)
        if not session:
            raise NotFoundError("OnboardingSession", cmd.session_id)
        if session.landlord_account_id != cmd.landlord_account_id:
            raise DomainError("Session does not belong to this landlord")

        p = session.payload
        room_id_by_number: dict[str, int] = {}
        customer_id_by_room: dict[str, int] = {}
        contract_id_by_room: dict[str, int] = {}

        # 1. Rooms
        for r in p.get("rooms", []):
            existing = await self.uow.rooms.find_by_number(r["room_number"])
            if existing:
                raise ConflictError(f"Phòng {r['room_number']} đã tồn tại")
            if r["status"] == Room.STATUS_RENTED:
                room = Room.import_rented(
                    room_number=r["room_number"], price=r["price"],
                    area=r.get("area"), description=r.get("description"),
                    import_source="WIZARD",
                )
            else:
                room = Room(
                    room_id=None, room_number=r["room_number"], price=r["price"],
                    area=r.get("area"), description=r.get("description"),
                    status=r["status"],
                )
            saved = await self.uow.rooms.add(room)
            room_id_by_number[r["room_number"]] = saved.room_id

        # 2. Tenants → Account + Customer (always create per spec decision)
        for t in p.get("tenants", []):
            username = t["phone"]
            existing_acc = await self.uow.accounts.find_by_username(username)
            if existing_acc:
                raise ConflictError(f"SĐT {username} đã có tài khoản")
            acc = Account(
                account_id=None, username=username,
                password=hash_password(username),
                full_name=t["full_name"], role=Account.ROLE_TENANT,
                status=Account.STATUS_ACTIVE, phone=t["phone"],
                cccd=t.get("cccd"), must_change_password=1,
            )
            saved_acc = await self.uow.accounts.add(acc)
            customer = Customer(
                customer_id=None, full_name=t["full_name"], phone=t["phone"],
                cccd=t.get("cccd"), account_id=saved_acc.account_id,
            )
            saved_cust = await self.uow.customers.add(customer)
            customer_id_by_room[t["room_number"]] = saved_cust.customer_id

        # 3. Contracts (per-room legacy or digital)
        for c in p.get("contracts", []):
            room_id = room_id_by_number[c["room_number"]]
            cust_id = customer_id_by_room[c["room_number"]]
            if c["import_mode"] == Contract.IMPORT_MODE_LEGACY:
                contract = Contract.import_legacy(
                    customer_id=cust_id, room_id=room_id,
                    start_date=date.fromisoformat(c["start_date"]),
                    end_date=date.fromisoformat(c["end_date"]),
                    deposit=c["deposit"],
                    legacy_paper_url=c.get("legacy_paper_url"),
                    note=c.get("note"),
                )
            else:
                contract = Contract(
                    contract_id=None, customer_id=cust_id, room_id=room_id,
                    start_date=date.fromisoformat(c["start_date"]),
                    end_date=date.fromisoformat(c["end_date"]),
                    deposit=c["deposit"], status=Contract.STATUS_DRAFT,
                    note=c.get("note"), import_mode=Contract.IMPORT_MODE_DIGITAL,
                )
            saved_contract = await self.uow.contracts.add(contract)
            contract_id_by_room[c["room_number"]] = saved_contract.contract_id

        # 4. Utility baselines
        for b in p.get("baselines", []):
            reading = UtilityReading(
                id=None,
                room_id=room_id_by_number[b["room_number"]],
                month=b["month"], year=b["year"],
                electric_start=b["electric_start"],
                electric_end=b["electric_start"],
                water_start=b["water_start"],
                water_end=b["water_start"],
                source="LEGACY_BASELINE",
            )
            await self.uow.utility_readings.add(reading)

        # 5. Outstanding bills
        for o in p.get("outstanding", []):
            contract_id = contract_id_by_room[o["room_number"]]
            bill = Bill.import_outstanding(
                contract_id=contract_id,
                month=o["month"], year=o["year"],
                total_amount=o["total_amount"],
                description=o.get("description", "Công nợ chuyển sang"),
            )
            await self.uow.bills.add(bill)

        # 6. Deposit payments (no bill — payment_origin='DEPOSIT_LEGACY')
        for d in p.get("deposits", []):
            cust_id = customer_id_by_room[d["room_number"]]
            payment = Payment.import_deposit_legacy(
                customer_id=cust_id,
                amount=d["amount"],
                paid_at=datetime.fromisoformat(d["paid_at"]),
                note=d.get("note"),
            )
            await self.uow.payments.add(payment)

        session.commit()
        updated = await self.uow.onboarding_sessions.update(session)
        await self.uow.commit()
        return updated
