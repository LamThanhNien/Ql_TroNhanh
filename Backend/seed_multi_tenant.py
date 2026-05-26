"""Multi-tenant seed — 1 admin + 3 landlords, each with rooms + tenants + bills.

Usage (from Backend/ directory):
    python seed_multi_tenant.py            # interactive confirm
    python seed_multi_tenant.py --yes      # skip confirm

This script is the multi-tenant equivalent of seed_data.py. It produces
data demonstrating tenant isolation:
- Same room_number "101" exists for landlord_a, landlord_b, and landlord_c
- Each landlord has independent customers, contracts, bills
- Admin can see all via /admin/* endpoints

WARNING: Deletes all existing data. Do NOT run against production.

Accounts:
    admin       / Admin@123456     (Admin)
    landlord_a  / Landlord@123456  (Landlord)
    landlord_b  / Landlord@123456  (Landlord)
    landlord_c  / Landlord@123456  (Landlord, locked)
    tenant_a1   / Tenant@123456    (Tenant of landlord_a, room 101)
    tenant_a2   / Tenant@123456    (Tenant of landlord_a, room 102)
    tenant_b1   / Tenant@123456    (Tenant of landlord_b, room 101)
"""

from __future__ import annotations

import asyncio
import sys
from datetime import date, datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.database import engine, async_session, Base
from app.utils.security import hash_password
from app.utils.tenant_context import tenant_scope_ctx
from app.domain.value_objects.tenant_scope import (
    ROLE_ADMIN,
    ROLE_LANDLORD,
    TenantScope,
)

# Register all ORM models with Base.metadata
import app.infrastructure.database.models  # noqa: F401

from app.infrastructure.database.models.account import Account
from app.infrastructure.database.models.customer import Customer
from app.infrastructure.database.models.room import Room
from app.infrastructure.database.models.contract import Contract
from app.infrastructure.database.models.bill import Bill
from app.infrastructure.database.models.bill_detail import BillDetail
from app.infrastructure.database.models.service import Service
from app.infrastructure.database.models.landlord_profile import LandlordProfile


async def _drop_and_recreate():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)


async def _seed_admin(session: AsyncSession) -> Account:
    admin = Account(
        username="admin",
        password=hash_password("Admin@123456"),
        full_name="Admin Hệ Thống",
        role=ROLE_ADMIN,
        status=1,
        must_change_password=0,
    )
    session.add(admin)
    await session.flush()
    return admin


async def _seed_landlord(
    session: AsyncSession,
    *,
    username: str,
    full_name: str,
    tax_code: str,
    house_address: str,
    locked: bool = False,
) -> Account:
    landlord = Account(
        username=username,
        password=hash_password("Landlord@123456"),
        full_name=full_name,
        role=ROLE_LANDLORD,
        status=0 if locked else 1,
        must_change_password=0,
    )
    session.add(landlord)
    await session.flush()

    profile = LandlordProfile(
        landlord_account_id=landlord.account_id,
        full_name=full_name,
        phone="0900000000",
        email=f"{username}@example.vn",
        house_address=house_address,
        tax_code=tax_code,
        invoice_form="1",
        invoice_symbol="1C26TQL",
    )
    session.add(profile)
    await session.flush()
    return landlord


async def _seed_landlord_data(session: AsyncSession, landlord: Account):
    """Within the landlord's tenant scope: seed rooms, services, customers,
    contracts, bills. Uses TenantScope to satisfy repository write guards
    (even though we bypass repos here)."""
    scope = TenantScope(
        actor_account_id=landlord.account_id,
        role=ROLE_LANDLORD,
        landlord_account_id=landlord.account_id,
    )
    with tenant_scope_ctx(scope):
        # 3 rooms with common numbers (proves composite unique)
        rooms = []
        for i, (num, price, status) in enumerate(
            [("101", 3_000_000, 1), ("102", 3_200_000, 1), ("201", 3_500_000, 0)]
        ):
            r = Room(
                landlord_account_id=landlord.account_id,
                room_number=num,
                price=price,
                area=20.0 + i * 2,
                status=status,
                address=f"{landlord.full_name}'s building",
            )
            session.add(r)
            rooms.append(r)
        await session.flush()

        # 1 service per landlord (electricity)
        svc = Service(
            landlord_account_id=landlord.account_id,
            service_name="Điện",
            unit_price=3500,
            unit="kWh",
        )
        session.add(svc)

        # 2 customers
        customers = []
        for i, name in enumerate([f"Khách hàng 1 của {landlord.username}",
                                  f"Khách hàng 2 của {landlord.username}"]):
            c = Customer(
                landlord_account_id=landlord.account_id,
                full_name=name,
                phone=f"09{landlord.account_id:02d}{i:06d}",
                cccd=f"{landlord.account_id:03d}{i:09d}",
                email=f"customer_{landlord.username}_{i}@test.vn",
            )
            session.add(c)
            customers.append(c)
        await session.flush()

        # 2 active contracts (room 101, 102 → customers 1, 2)
        contracts = []
        for room, customer in zip(rooms[:2], customers):
            ct = Contract(
                landlord_account_id=landlord.account_id,
                customer_id=customer.customer_id,
                room_id=room.room_id,
                start_date=date(2026, 1, 1),
                end_date=date(2026, 12, 31),
                deposit=room.price,
                status=2,  # ACTIVE
                tax_mode="LANDLORD_BEARS",
            )
            session.add(ct)
            contracts.append(ct)
        await session.flush()

        # 1 bill per contract for May 2026
        for ct in contracts:
            bill = Bill(
                landlord_account_id=landlord.account_id,
                contract_id=ct.contract_id,
                month=5,
                year=2026,
                total_amount=ct.deposit,
                subtotal_amount=ct.deposit,
                vat_amount=0,
                paid=0,
                signature_status=0,
                due_date=date(2026, 5, 10),
            )
            session.add(bill)
            await session.flush()
            session.add(BillDetail(
                bill_id=bill.bill_id,
                type="ROOM",
                description="Tiền phòng",
                quantity=1,
                unit_price=ct.deposit,
                amount=ct.deposit,
            ))
        await session.flush()


async def _seed_tenant_accounts(session: AsyncSession, landlord_a: Account):
    """Link 2 tenant accounts to landlord_a's customers (for tenant login)."""
    # Find landlord_a's first customer
    scope = TenantScope(
        actor_account_id=landlord_a.account_id,
        role=ROLE_LANDLORD,
        landlord_account_id=landlord_a.account_id,
    )
    with tenant_scope_ctx(scope):
        from sqlalchemy import select
        result = await session.execute(
            select(Customer)
            .where(Customer.landlord_account_id == landlord_a.account_id)
            .order_by(Customer.customer_id)
        )
        customers = result.scalars().all()

    tenants = []
    for i, c in enumerate(customers):
        username = f"tenant_a{i + 1}"
        t = Account(
            username=username,
            password=hash_password("Tenant@123456"),
            full_name=c.full_name,
            role=2,
            status=1,
            must_change_password=0,
        )
        session.add(t)
        await session.flush()
        c.account_id = t.account_id
        tenants.append(t)
    await session.flush()
    return tenants


async def seed_all():
    print("Dropping all tables + recreating from metadata...")
    await _drop_and_recreate()

    async with async_session() as session:
        print("Seeding admin...")
        admin = await _seed_admin(session)

        print("Seeding 3 landlords...")
        landlord_a = await _seed_landlord(
            session,
            username="landlord_a",
            full_name="Nguyễn Văn A",
            tax_code="8765432101",
            house_address="198 Trường Chinh, Hà Nội",
        )
        landlord_b = await _seed_landlord(
            session,
            username="landlord_b",
            full_name="Trần Thị B",
            tax_code="8765432102",
            house_address="42 Phạm Văn Đồng, Hà Nội",
        )
        landlord_c = await _seed_landlord(
            session,
            username="landlord_c",
            full_name="Lê Văn C",
            tax_code="8765432103",
            house_address="12 Lê Lợi, Hà Nội",
            locked=True,
        )

        print("Seeding data for each landlord (rooms, services, customers, contracts, bills)...")
        for ll in (landlord_a, landlord_b):
            await _seed_landlord_data(session, ll)

        print("Linking tenant accounts to landlord_a's customers...")
        await _seed_tenant_accounts(session, landlord_a)

        await session.commit()
        print("Done.")
        print()
        print("Credentials:")
        print("  admin       / Admin@123456")
        print("  landlord_a  / Landlord@123456")
        print("  landlord_b  / Landlord@123456")
        print("  landlord_c  / Landlord@123456  (LOCKED)")
        print("  tenant_a1   / Tenant@123456")
        print("  tenant_a2   / Tenant@123456")


def main():
    if "--yes" not in sys.argv:
        ans = input("This will DROP ALL TABLES. Continue? [y/N] ")
        if ans.strip().lower() not in ("y", "yes"):
            print("Aborted.")
            return
    asyncio.run(seed_all())


if __name__ == "__main__":
    main()
