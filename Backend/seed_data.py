"""
Seed script — comprehensive test data covering every UI state.

Usage (from Backend/ directory):
    python seed_data.py            # interactive confirm
    python seed_data.py --yes      # skip confirm

Requirements:
    - .env file with SECRET_KEY set
    - All dependencies installed (pip install -r requirements.txt)

WARNING: This script DELETES all existing data before inserting test data.
         Do NOT run against a production database.

Coverage matrix (every status / variant the UI can render):
    • Accounts       roles 0/1/2, status active/locked, must_change_password 0/1
    • Rooms          status 0/1/2 (Empty/Rented/Maintenance), with RoomImages
    • Contracts      status 0/1/2/3/4 + tax_mode LANDLORD_BEARS / TENANT_PASSTHROUGH
    • Signatures     LandlordSigned (1 sig) + Active (2 sigs) + OTP used/unused
    • Bills          paid 0/1, due past/future, signature_status 0/1/2
    • Payments       status 0/1, methods: Chuyển khoản, Tiền mặt, QR Code
    • Requests       status 0/1/2 + with/without response
    • Notifications  type 0/1/2/3/4, is_read true/false, sender system/landlord
    • Utilities      source MANUAL/IOT, confirmation_status CONFIRMED/PENDING_CONFIRM
    • Residence      DRAFT / SUBMITTED / CONFIRMED + occupant flag variants
    • IoT devices    active + inactive mappings, with cumulative readings
    • LandlordCert   encrypted password + valid date range
    • ActivityLog    variety of action / target_type values for filter testing

Accounts created:
    admin         / Admin@123456     (Admin, Active)
    landlord      / Landlord@123456  (Landlord, Active)
    tenant_an     / Tenant@123456    (Tenant, Active, P201)
    tenant_binh   / Tenant@123456    (Tenant, Active, P202 — passthrough VAT)
    tenant_cuong  / Tenant@123456    (Tenant, Active, P301 — expiring)
    tenant_phuong / Tenant@123456    (Tenant, Locked, P302)
    tenant_giang  / Tenant@123456    (Tenant, Active, no contract)
    tenant_new    / Tenant@123456    (Tenant, Active, must_change_password=1)
    tenant_hai    / Tenant@123456    (Tenant, Active, P501 legacy import, must_change_password=1)
    tenant_khanh  / Tenant@123456    (Tenant, Active, P502 legacy CSV, must_change_password=1)
"""

from __future__ import annotations

import asyncio
import hashlib
import sys
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import engine, async_session, Base
from app.utils.security import hash_password
from app.application.services.cert_password_crypto import encrypt_password
from app.utils.tenant_context import tenant_scope_ctx
from app.domain.value_objects.tenant_scope import ROLE_LANDLORD, TenantScope

# Register all ORM models with Base.metadata
import app.infrastructure.database.models  # noqa: F401

from app.infrastructure.database.models.account import Account
from app.infrastructure.database.models.customer import Customer
from app.infrastructure.database.models.room import Room
from app.infrastructure.database.models.service import Service
from app.infrastructure.database.models.room_service import RoomService
from app.infrastructure.database.models.contract import Contract
from app.infrastructure.database.models.so_dien_nuoc import SoDienNuoc
from app.infrastructure.database.models.bill import Bill
from app.infrastructure.database.models.bill_detail import BillDetail
from app.infrastructure.database.models.payment import Payment
from app.infrastructure.database.models.request import Request
from app.infrastructure.database.models.notification import Notification
from app.infrastructure.database.models.config import SystemConfig
from app.infrastructure.database.models.landlord_profile import LandlordProfile
from app.infrastructure.database.models.landlord_certificate import LandlordCertificate
from app.infrastructure.database.models.activity_log import ActivityLog
from app.infrastructure.database.models.contract_signature import ContractSignatureModel
from app.infrastructure.database.models.otp_verification import OTPVerificationModel
from app.infrastructure.database.models.room_image import RoomImage
from app.infrastructure.database.models.residence import (
    ResidenceDeclaration,
    ResidenceOccupant,
)
from app.infrastructure.database.models.iot_device_map import IotDeviceMapModel
from app.infrastructure.database.models.onboarding_session import OnboardingSession


# ── Constants / helpers ──────────────────────────────────────────────────────

TODAY = date(2026, 4, 3)
NOW = datetime(2026, 4, 3, 9, 0, tzinfo=timezone.utc)

# Minimal 1x1 transparent PNG (base64) — used as placeholder signature image
PNG_1PX_B64 = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4"
    "2mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)
SIGNATURE_DATA_URL = f"data:image/png;base64,{PNG_1PX_B64}"


def ago(days: int = 0, months: int = 0) -> date:
    return TODAY - timedelta(days=days + months * 30)


def ahead(days: int = 0, months: int = 0) -> date:
    return TODAY + timedelta(days=days + months * 30)


def sha256_str(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


# ── Clear ────────────────────────────────────────────────────────────────────

async def clear_all(db: AsyncSession) -> None:
    """Delete all rows from all tables in FK-safe order."""
    print("  Clearing existing data...")
    tables = [
        OnboardingSession,
        ActivityLog, OTPVerificationModel, ContractSignatureModel,
        ResidenceOccupant, ResidenceDeclaration,
        Notification, Payment, BillDetail, Bill,
        SoDienNuoc, RoomService, RoomImage, IotDeviceMapModel,
        Request, Contract, Customer, Room, Service,
        LandlordCertificate,
        Account, LandlordProfile, SystemConfig,
    ]
    for model in tables:
        await db.execute(delete(model))
    await db.commit()
    print("  Done.")


# ── Seed pieces ──────────────────────────────────────────────────────────────

async def seed_config(db: AsyncSession, landlord_id: int) -> SystemConfig:
    print("  Seeding SystemConfig (landlord-scoped)...")
    config = SystemConfig(
        landlord_account_id=landlord_id,
        website_name="Quản Lý Nhà Trọ",
        contact_phone="0901234567",
        contact_email="landlord@example.com",
        address="123 Đường Lê Lợi, Quận 1, TP.HCM",
        bank_short_code="VCB",
        bank_account_number="1234567890",
        bank_account_name="NGUYEN VAN A",
        sepay_webhook_token="sepay-test-token-abc123",
        electric_price=3500,
        water_price=15000,
        # VN 2026 tax (Luật GTGT 48/2024 + Luật TNCN 2025).
        tax_threshold_vnd=500_000_000,
        tax_vat_rate=0.05,
        tax_pit_rate=0.02,
        tax_pit_basis="EXCESS",
        tax_business_code="55203",
        tax_authority_name="Chi cục Thuế Quận 1",
        tax_authority_code="0301",
        tax_declaration_kind="FIRST",
        tax_business_address="123 Đường Lê Lợi, Phường Bến Nghé, Quận 1",
        tax_business_district="Quận 1",
        tax_business_province="TP. Hồ Chí Minh",
        tax_law_reference="Luật GTGT 48/2024 + Luật TNCN 2025 (01/01/2026)",
        meter_mode="MANUAL",
    )
    db.add(config)
    return config


async def seed_landlord_profile(db: AsyncSession, landlord_id: int) -> LandlordProfile:
    print("  Seeding LandlordProfile...")
    profile = LandlordProfile(
        landlord_account_id=landlord_id,
        full_name="Nguyễn Văn A",
        cccd="079123456789",
        cccd_issue_date="15/06/2020",
        cccd_issue_place="Cục CS QLHC về TTXH - Hà Nội",
        date_of_birth="01/01/1975",
        gender="Nam",
        place_of_origin="Hà Nội",
        address="456 Đường Nguyễn Trãi, Quận 5, TP.HCM",
        permanent_address="456 Đường Nguyễn Trãi, Quận 5, TP.HCM",
        phone="0901234567",
        email="landlord@example.com",
        house_address="123 Đường Lê Lợi, Quận 1, TP.HCM",
        signature_image=SIGNATURE_DATA_URL,
        tax_code="0312345678",
        invoice_symbol="1C26TVA",
        invoice_form="1",
    )
    db.add(profile)
    return profile


async def seed_accounts(db: AsyncSession) -> dict[str, Account]:
    print("  Seeding Accounts (10 — covers all role/status/must_change variants + 2 legacy onboarding)...")
    pw_admin = hash_password("Admin@123456")
    pw_landlord = hash_password("Landlord@123456")
    pw_tenant = hash_password("Tenant@123456")

    accs = {
        "admin": Account(
            username="admin", password=pw_admin,
            full_name="Super Admin", phone="0900000001", email="admin@example.com",
            role=0, status=1, must_change_password=0,
        ),
        "landlord": Account(
            username="landlord", password=pw_landlord,
            full_name="Nguyễn Văn A (Chủ trọ)", phone="0901234567",
            email="landlord@example.com",
            role=1, status=1, must_change_password=0,
        ),
        "an": Account(
            username="tenant_an", password=pw_tenant,
            full_name="Nguyễn Văn An", phone="0912345678", email="an@example.com",
            cccd="079111111111",
            role=2, status=1, must_change_password=0,
        ),
        "binh": Account(
            username="tenant_binh", password=pw_tenant,
            full_name="Trần Thị Bình", phone="0923456789", email="binh@example.com",
            cccd="079222222222",
            role=2, status=1, must_change_password=0,
        ),
        "cuong": Account(
            username="tenant_cuong", password=pw_tenant,
            full_name="Lê Văn Cường", phone="0934567890", email="cuong@example.com",
            cccd="079333333333",
            role=2, status=1, must_change_password=0,
        ),
        # Locked tenant — UI must show status=0 badge
        "phuong": Account(
            username="tenant_phuong", password=pw_tenant,
            full_name="Vũ Thị Phương", phone="0945678901", email="phuong@example.com",
            cccd="079444444444",
            role=2, status=0, must_change_password=0,
        ),
        # Tenant w/ account, no contract — for notif picker test + "—" CT01 column
        "giang": Account(
            username="tenant_giang", password=pw_tenant,
            full_name="Đỗ Thị Giang", phone="0978901234", email="giang@example.com",
            cccd="079777777777",
            role=2, status=1, must_change_password=0,
        ),
        # Forced password change (must_change_password=1) — login redirect test
        "new": Account(
            username="tenant_new", password=pw_tenant,
            full_name="Phan Văn Tân", phone="0989012345", email="new@example.com",
            cccd="079888888888",
            role=2, status=1, must_change_password=1,
        ),
        # Legacy tenant — auto-created during Onboarding wizard
        "hai": Account(
            username="tenant_hai", password=pw_tenant,
            full_name="Bùi Văn Hải", phone="0911223344", email="hai@example.com",
            cccd="079999999991",
            role=2, status=1, must_change_password=1,  # forced — was just created
        ),
        "khanh": Account(
            username="tenant_khanh", password=pw_tenant,
            full_name="Đặng Thị Khánh", phone="0922334455", email="khanh@example.com",
            cccd="079999999992",
            role=2, status=1, must_change_password=1,
        ),
    }
    for acc in accs.values():
        db.add(acc)
    await db.flush()
    return accs


async def seed_landlord_cert(db: AsyncSession, landlord_account_id: int) -> LandlordCertificate:
    print("  Seeding LandlordCertificate...")
    cert = LandlordCertificate(
        landlord_account_id=landlord_account_id,
        cert_path="certs/landlord_demo.p12",
        cert_password_encrypted=encrypt_password("demo-cert-password"),
        cert_subject_dn="CN=NGUYEN VAN A,O=Quan Ly Tro Demo,C=VN",
        cert_issuer_dn="CN=VNPT-CA TEST,O=VNPT,C=VN",
        cert_serial="0123456789ABCDEF",
        cert_valid_from=datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc),
        cert_valid_to=datetime(2028, 12, 31, 23, 59, tzinfo=timezone.utc),
    )
    db.add(cert)
    await db.flush()
    return cert


async def seed_services(db: AsyncSession, landlord_id: int) -> dict[str, Service]:
    print("  Seeding Services (defaults + extras)...")
    services = {
        # Default — UI hides these from the services page list (filtered)
        "electric": Service(
            landlord_account_id=landlord_id,
            service_name="Tiền điện", unit_price=3500, unit="kWh",
            description="Điện theo chỉ số công tơ",
        ),
        "water": Service(
            landlord_account_id=landlord_id,
            service_name="Tiền nước", unit_price=15000, unit="m³",
            description="Nước theo đồng hồ",
        ),
        # Extras — visible in /services
        "internet": Service(
            landlord_account_id=landlord_id,
            service_name="Internet", unit_price=150000, unit="tháng",
            description="Cáp quang 100Mbps",
        ),
        "cleaning": Service(
            landlord_account_id=landlord_id,
            service_name="Phí vệ sinh", unit_price=50000, unit="tháng",
            description="Thu gom rác, vệ sinh hành lang",
        ),
        "parking_xm": Service(
            landlord_account_id=landlord_id,
            service_name="Giữ xe máy", unit_price=100000, unit="xe/tháng",
            description="Bãi giữ xe có mái che, camera",
        ),
        "parking_oto": Service(
            landlord_account_id=landlord_id,
            service_name="Giữ xe ô tô", unit_price=800000, unit="xe/tháng",
            description="Sảnh tầng trệt — đăng ký trước",
        ),
    }
    for svc in services.values():
        db.add(svc)
    await db.flush()
    return services


async def seed_rooms(db: AsyncSession, landlord_id: int) -> dict[str, Room]:
    print("  Seeding Rooms (12 — all statuses + 2 legacy onboarding)...")
    def _r(**kw):
        return Room(landlord_account_id=landlord_id, **kw)
    rooms = {
        # Empty (status=0) — 4 variants
        "P101": _r(room_number="P101", price=3_000_000, area=18.0,
                   address="Tầng 1, Phòng 01", status=0,
                   description="Phòng trống, vừa sửa xong"),
        "P102": _r(room_number="P102", price=3_500_000, area=20.0,
                   address="Tầng 1, Phòng 02", status=0,
                   description="Có ban công nhỏ"),
        "P103": _r(room_number="P103", price=3_200_000, area=19.0,
                   address="Tầng 1, Phòng 03", status=0,
                   description="Khách huỷ hợp đồng — có lịch sử"),
        "P104": _r(room_number="P104", price=3_500_000, area=20.0,
                   address="Tầng 1, Phòng 04", status=0,
                   description="Mới đăng tin, chưa có lịch sử"),
        # Rented (status=1) — 4 variants
        "P201": _r(room_number="P201", price=4_000_000, area=22.0,
                   address="Tầng 2, Phòng 01", status=1,
                   description="Phòng ghép — 2 khách"),
        "P202": _r(room_number="P202", price=4_500_000, area=25.0,
                   address="Tầng 2, Phòng 02", status=1,
                   description="Khách chịu thuế (TENANT_PASSTHROUGH)"),
        "P301": _r(room_number="P301", price=5_000_000, area=30.0,
                   address="Tầng 3, Phòng 01", status=1,
                   description="Hợp đồng sắp hết hạn"),
        "P302": _r(room_number="P302", price=3_000_000, area=18.0,
                   address="Tầng 3, Phòng 02", status=1,
                   description="Khách thuê đang bị khoá tài khoản"),
        # Maintenance (status=2) — 2 variants
        "P401": _r(room_number="P401", price=4_000_000, area=22.0,
                   address="Tầng 4, Phòng 01", status=2,
                   description="Đang sửa chữa điện nước"),
        "P402": _r(room_number="P402", price=4_500_000, area=24.0,
                   address="Tầng 4, Phòng 02", status=2,
                   description="Sơn lại tường, dự kiến xong 30/04"),
        # Legacy imported via Onboarding wizard (status=1 RENTED, import_source set)
        "P501": _r(room_number="P501", price=3_800_000, area=21.0,
                   address="Tầng 5, Phòng 01", status=1,
                   description="Phòng cũ — đã thuê trước khi onboard hệ thống (Wizard)",
                   import_source="WIZARD"),
        "P502": _r(room_number="P502", price=4_200_000, area=23.0,
                   address="Tầng 5, Phòng 02", status=1,
                   description="Phòng cũ — import qua CSV bulk",
                   import_source="CSV"),
    }
    for r in rooms.values():
        db.add(r)
    await db.flush()
    return rooms


async def seed_room_images(db: AsyncSession, rooms: dict[str, Room]) -> None:
    print("  Seeding RoomImages...")
    # Primary + secondary image per rented room (paths may not exist on disk;
    # /rooms uses the URL even if 404 — clicking just shows broken icon).
    img_specs = [
        ("P201", "p201_front.jpg",  True),
        ("P201", "p201_inside.jpg", False),
        ("P202", "p202_front.jpg",  True),
        ("P301", "p301_front.jpg",  True),
        ("P301", "p301_balcony.jpg", False),
        ("P302", "p302_front.jpg",  True),
        ("P101", "p101_listing.jpg", True),
        ("P401", "p401_repair.jpg",  True),
    ]
    for room_key, fname, primary in img_specs:
        db.add(RoomImage(
            room_id=rooms[room_key].room_id,
            file_name=fname,
            file_path=f"rooms/{rooms[room_key].room_id}/{fname}",
            is_primary=primary,
        ))


async def seed_room_services(
    db: AsyncSession,
    rooms: dict[str, Room],
    services: dict[str, Service],
) -> None:
    print("  Seeding RoomServices...")
    pairs: list[tuple[str, str]] = [
        # P201: electric, water, internet, cleaning
        ("P201", "electric"), ("P201", "water"),
        ("P201", "internet"), ("P201", "cleaning"),
        # P202: electric, water, internet, parking_xm
        ("P202", "electric"), ("P202", "water"),
        ("P202", "internet"), ("P202", "parking_xm"),
        # P301: electric, water, cleaning
        ("P301", "electric"), ("P301", "water"), ("P301", "cleaning"),
        # P302: electric, water (minimal)
        ("P302", "electric"), ("P302", "water"),
    ]
    for r_key, s_key in pairs:
        db.add(RoomService(
            room_id=rooms[r_key].room_id,
            service_id=services[s_key].service_id,
        ))


async def seed_customers(
    db: AsyncSession,
    accs: dict[str, Account],
    landlord_id: int,
) -> dict[str, Customer]:
    print("  Seeding Customers...")
    def _c(**kw):
        return Customer(landlord_account_id=landlord_id, **kw)
    customers = {
        "an": _c(
            full_name="Nguyễn Văn An", phone="0912345678",
            email="an@example.com", cccd="079111111111",
            date_of_birth="15/03/1995", gender="Nam",
            place_of_origin="Hà Nội",
            address="P201, 123 Lê Lợi, Q1",
            permanent_address="Xã X, Huyện Y, Hà Nội",
            account_id=accs["an"].account_id,
        ),
        "binh": _c(
            full_name="Trần Thị Bình", phone="0923456789",
            email="binh@example.com", cccd="079222222222",
            date_of_birth="20/07/1998", gender="Nữ",
            place_of_origin="TP.HCM",
            address="P202, 123 Lê Lợi, Q1", permanent_address="Quận 9, TP.HCM",
            account_id=accs["binh"].account_id,
        ),
        "cuong": _c(
            full_name="Lê Văn Cường", phone="0934567890",
            email="cuong@example.com", cccd="079333333333",
            date_of_birth="10/11/1990", gender="Nam",
            place_of_origin="Đà Nẵng",
            address="P301, 123 Lê Lợi, Q1",
            permanent_address="Quận Hải Châu, Đà Nẵng",
            account_id=accs["cuong"].account_id,
        ),
        "phuong": _c(
            full_name="Vũ Thị Phương", phone="0945678901",
            email="phuong@example.com", cccd="079444444444",
            date_of_birth="05/05/1997", gender="Nữ",
            place_of_origin="Cần Thơ",
            address="P302, 123 Lê Lợi, Q1",
            permanent_address="Quận Ninh Kiều, Cần Thơ",
            account_id=accs["phuong"].account_id,
        ),
        # Walk-in (no account) — DRAFT contract uses one
        "dung": _c(
            full_name="Phạm Thị Dung", phone="0956789012",
            cccd="079555555555",
            date_of_birth="25/09/1993", gender="Nữ",
            place_of_origin="Hải Phòng",
        ),
        "em": _c(
            full_name="Hoàng Văn Em", phone="0967890123",
            cccd="079666666666",
            date_of_birth="14/02/2000", gender="Nam",
            place_of_origin="Nghệ An",
        ),
        # Has account but no contract — verifies "—" CT01 column + notif picker
        "giang": _c(
            full_name="Đỗ Thị Giang", phone="0978901234",
            email="giang@example.com", cccd="079777777777",
            date_of_birth="08/12/1996", gender="Nữ",
            place_of_origin="Bình Dương",
            account_id=accs["giang"].account_id,
        ),
        # Legacy tenant imported via Onboarding (P501)
        "hai": _c(
            full_name="Bùi Văn Hải", phone="0911223344",
            email="hai@example.com", cccd="079999999991",
            date_of_birth="22/06/1992", gender="Nam",
            place_of_origin="Quảng Nam",
            address="P501, 123 Lê Lợi, Q1",
            permanent_address="Hội An, Quảng Nam",
            account_id=accs["hai"].account_id,
        ),
        # Legacy tenant imported via Onboarding (P502)
        "khanh": _c(
            full_name="Đặng Thị Khánh", phone="0922334455",
            email="khanh@example.com", cccd="079999999992",
            date_of_birth="11/11/1994", gender="Nữ",
            place_of_origin="Quảng Ngãi",
            address="P502, 123 Lê Lợi, Q1",
            permanent_address="Đức Phổ, Quảng Ngãi",
            account_id=accs["khanh"].account_id,
        ),
    }
    for c in customers.values():
        db.add(c)
    await db.flush()
    return customers


def _hash_contract(c: Contract) -> str:
    """Stable hash mimicking domain ContractHasher output."""
    payload = (
        f"{c.contract_id}|{c.customer_id}|{c.room_id}|"
        f"{c.start_date}|{c.end_date}|{c.deposit}|{c.tax_mode}"
    )
    return sha256_str(payload)


async def seed_contracts(
    db: AsyncSession,
    rooms: dict[str, Room],
    customers: dict[str, Customer],
    landlord_id: int,
) -> dict[str, Contract]:
    print("  Seeding Contracts (all 5 statuses + tax_mode variants)...")
    def _ct(**kw):
        return Contract(landlord_account_id=landlord_id, **kw)
    contracts = {
        # status=0 Draft — landlord hasn't signed yet
        "draft": _ct(
            customer_id=customers["dung"].customer_id,
            room_id=rooms["P101"].room_id,
            start_date=ahead(days=7),
            end_date=ahead(months=12, days=7),
            deposit=3_000_000,
            status=0,
            note="Khách mới, chờ chủ trọ ký",
        ),
        # status=1 LandlordSigned — waiting for tenant to sign (button enabled)
        "landlord_signed": _ct(
            customer_id=customers["em"].customer_id,
            room_id=rooms["P102"].room_id,
            start_date=ahead(days=3),
            end_date=ahead(months=12, days=3),
            deposit=3_500_000,
            status=1,
            note="Chủ trọ đã ký, chờ khách thuê ký",
        ),
        # status=2 Active — P201 (LANDLORD_BEARS — landlord khai thuế)
        "active_p201": _ct(
            customer_id=customers["an"].customer_id,
            room_id=rooms["P201"].room_id,
            start_date=ago(months=6),
            end_date=ahead(months=6),
            deposit=4_000_000,
            status=2,
            tax_mode="LANDLORD_BEARS",
        ),
        # status=2 Active — P201 second tenant (multi-tenant on same room)
        "active_p201_second": _ct(
            customer_id=customers["dung"].customer_id,
            room_id=rooms["P201"].room_id,
            start_date=ago(months=4),
            end_date=ahead(months=8),
            deposit=2_000_000,
            status=2,
            tax_mode="LANDLORD_BEARS",
            note="Khách ở ghép cùng phòng P201",
        ),
        # status=2 Active — P202 (TENANT_PASSTHROUGH — bills get +5% VAT)
        "active_p202": _ct(
            customer_id=customers["binh"].customer_id,
            room_id=rooms["P202"].room_id,
            start_date=ago(months=3),
            end_date=ahead(months=9),
            deposit=4_500_000,
            status=2,
            tax_mode="TENANT_PASSTHROUGH",
            note="Khách chịu thuế VAT 5% trên doanh thu",
        ),
        # status=2 Active — P301 expiring soon (25 days left → renewal banner)
        "active_p301": _ct(
            customer_id=customers["cuong"].customer_id,
            room_id=rooms["P301"].room_id,
            start_date=ago(months=11),
            end_date=ahead(days=25),
            deposit=5_000_000,
            status=2,
            tax_mode="LANDLORD_BEARS",
            note="Sắp hết hạn — nhắc gia hạn",
        ),
        # status=2 Active — P302 with locked tenant account
        "active_p302": _ct(
            customer_id=customers["phuong"].customer_id,
            room_id=rooms["P302"].room_id,
            start_date=ago(months=2),
            end_date=ahead(months=10),
            deposit=3_000_000,
            status=2,
            tax_mode="LANDLORD_BEARS",
        ),
        # status=3 Ended — P103 historical
        "ended": _ct(
            customer_id=customers["dung"].customer_id,
            room_id=rooms["P103"].room_id,
            start_date=ago(months=14),
            end_date=ago(months=2),
            deposit=3_200_000,
            status=3,
            note="Hợp đồng đã kết thúc bình thường",
        ),
        # status=4 Cancelled — P103 second attempt
        "cancelled": _ct(
            customer_id=customers["em"].customer_id,
            room_id=rooms["P103"].room_id,
            start_date=ago(months=1),
            end_date=ahead(months=11),
            deposit=3_200_000,
            status=4,
            note="Khách huỷ vì lý do cá nhân",
        ),
        # status=2 Active — P501 imported via legacy paper (Onboarding wizard)
        "legacy_p501": _ct(
            customer_id=customers["hai"].customer_id,
            room_id=rooms["P501"].room_id,
            start_date=ago(months=8),
            end_date=ahead(months=4),
            deposit=3_800_000,
            status=2,
            tax_mode="LANDLORD_BEARS",
            import_mode="LEGACY_PAPER",
            legacy_paper_url="uploads/contracts/legacy/p501_paper.pdf",
            imported_at=NOW - timedelta(days=5),
            note="Import từ hợp đồng giấy cũ qua Onboarding wizard",
        ),
        # status=2 Active — P502 imported via CSV bulk
        "legacy_p502": _ct(
            customer_id=customers["khanh"].customer_id,
            room_id=rooms["P502"].room_id,
            start_date=ago(months=10),
            end_date=ahead(months=2),
            deposit=4_200_000,
            status=2,
            tax_mode="LANDLORD_BEARS",
            import_mode="LEGACY_PAPER",
            legacy_paper_url=None,
            imported_at=NOW - timedelta(days=3),
            note="Import qua CSV bulk — không kèm file PDF",
        ),
    }
    for c in contracts.values():
        db.add(c)
    await db.flush()

    # Compute content_hash + version after PK is assigned (signed contracts only)
    for key in ("landlord_signed", "active_p201", "active_p201_second",
                "active_p202", "active_p301", "active_p302"):
        c = contracts[key]
        c.content_hash = _hash_contract(c)
    await db.flush()
    return contracts


async def seed_contract_signatures(
    db: AsyncSession,
    contracts: dict[str, Contract],
    accs: dict[str, Account],
    customers: dict[str, Customer],
) -> None:
    print("  Seeding ContractSignatures + OTPVerifications...")

    customer_account_map = {
        contracts["active_p201"].contract_id: accs["an"],
        contracts["active_p201_second"].contract_id: None,  # walk-in cust_dung
        contracts["active_p202"].contract_id: accs["binh"],
        contracts["active_p301"].contract_id: accs["cuong"],
        contracts["active_p302"].contract_id: accs["phuong"],
    }

    landlord = accs["landlord"]
    sign_time_base = NOW - timedelta(days=10)

    # status=1 LandlordSigned — only landlord signature row
    db.add(ContractSignatureModel(
        contract_id=contracts["landlord_signed"].contract_id,
        signer_id=landlord.account_id,
        signer_role=1,
        signature_image=SIGNATURE_DATA_URL,
        otp_hash=sha256_str("123456"),
        otp_verified_at=sign_time_base,
        signer_ip="127.0.0.1",
        signer_user_agent="Mozilla/5.0 (Seed)",
        signed_at=sign_time_base,
    ))
    # OTP — landlord-signed contract: customer em is walk-in (no account),
    # so no tenant-side OTP exists yet. Skip.

    # status=2 Active — 2 signatures (landlord + tenant) per signed contract
    for key, tenant_acc in customer_account_map.items():
        db.add(ContractSignatureModel(
            contract_id=key,
            signer_id=landlord.account_id,
            signer_role=1,
            signature_image=SIGNATURE_DATA_URL,
            otp_hash=sha256_str("111111"),
            otp_verified_at=sign_time_base,
            signer_ip="127.0.0.1",
            signer_user_agent="Mozilla/5.0 (Seed)",
            signed_at=sign_time_base,
        ))
        if tenant_acc is not None:
            db.add(ContractSignatureModel(
                contract_id=key,
                signer_id=tenant_acc.account_id,
                signer_role=2,
                signature_image=SIGNATURE_DATA_URL,
                otp_hash=sha256_str("222222"),
                otp_verified_at=sign_time_base + timedelta(minutes=5),
                signer_ip="127.0.0.1",
                signer_user_agent="Mozilla/5.0 (Seed Tenant)",
                signed_at=sign_time_base + timedelta(minutes=5),
            ))
            # OTP — used, expired (history of past sign)
            db.add(OTPVerificationModel(
                account_id=tenant_acc.account_id,
                contract_id=key,
                otp_hash=sha256_str("222222"),
                purpose="contract_sign",
                expires_at=sign_time_base + timedelta(minutes=15),
                used=True,
            ))


async def seed_so_dien_nuoc(
    db: AsyncSession,
    rooms: dict[str, Room],
    landlord_id: int,
) -> None:
    print("  Seeding SoDienNuoc (MANUAL + IOT, mostly CONFIRMED + 1 PENDING)...")
    confirmed_at = NOW - timedelta(days=2)

    entries: list[SoDienNuoc] = []

    def manual(room: Room, m: int, y: int, e0: float, e1: float, w0: float, w1: float):
        entries.append(SoDienNuoc(
            landlord_account_id=landlord_id,
            room_id=room.room_id, month=m, year=y,
            electric_start=e0, electric_end=e1,
            water_start=w0, water_end=w1,
            source="MANUAL", confirmation_status="CONFIRMED",
            confirmed_at=confirmed_at,
        ))

    def iot(room: Room, m: int, y: int, e0: float, e1: float, w0: float, w1: float,
            confirmed: bool = True):
        entries.append(SoDienNuoc(
            landlord_account_id=landlord_id,
            room_id=room.room_id, month=m, year=y,
            electric_start=e0, electric_end=e1,
            water_start=w0, water_end=w1,
            source="IOT",
            confirmation_status="CONFIRMED" if confirmed else "PENDING_CONFIRM",
            confirmed_at=confirmed_at if confirmed else None,
        ))

    # P201 — Jan/Feb manual; March IOT (CONFIRMED)
    manual(rooms["P201"], 1, 2026, 1000, 1140, 200, 214)
    manual(rooms["P201"], 2, 2026, 1140, 1285, 214, 229)
    iot(rooms["P201"], 3, 2026, 1285, 1432, 229, 244, confirmed=True)
    # P202 — all manual
    manual(rooms["P202"], 1, 2026, 500, 665, 80, 97)
    manual(rooms["P202"], 2, 2026, 665, 830, 97, 114)
    manual(rooms["P202"], 3, 2026, 830, 998, 114, 132)
    # P301 — manual + March IOT pending (UI shows "Xác nhận" button)
    manual(rooms["P301"], 1, 2026, 2000, 2180, 350, 368)
    manual(rooms["P301"], 2, 2026, 2180, 2360, 368, 386)
    iot(rooms["P301"], 3, 2026, 2360, 2545, 386, 405, confirmed=False)
    # P302 — manual (only Feb/Mar — newer contract)
    manual(rooms["P302"], 2, 2026, 300, 430, 50, 63)
    manual(rooms["P302"], 3, 2026, 430, 562, 63, 77)

    # P501 / P502 — LEGACY_BASELINE (start == end, no usage; baseline frozen at onboarding)
    entries.append(SoDienNuoc(
        landlord_account_id=landlord_id,
        room_id=rooms["P501"].room_id, month=3, year=2026,
        electric_start=2500, electric_end=2500,
        water_start=400, water_end=400,
        source="LEGACY_BASELINE", confirmation_status="CONFIRMED",
        confirmed_at=confirmed_at,
    ))
    entries.append(SoDienNuoc(
        landlord_account_id=landlord_id,
        room_id=rooms["P502"].room_id, month=3, year=2026,
        electric_start=1800, electric_end=1800,
        water_start=320, water_end=320,
        source="LEGACY_BASELINE", confirmation_status="CONFIRMED",
        confirmed_at=confirmed_at,
    ))

    for entry in entries:
        db.add(entry)
    await db.flush()


# ── Bills + payments helper ──────────────────────────────────────────────────

def _make_bill(contract_id: int, month: int, year: int, due_date: date,
               paid: int, landlord_id: int) -> Bill:
    return Bill(
        landlord_account_id=landlord_id,
        contract_id=contract_id, month=month, year=year,
        due_date=due_date, paid=paid, total_amount=0,
    )


def _add_details(
    db: AsyncSession,
    bill: Bill,
    room_price: int,
    month: int,
    elec_usage: float,
    water_usage: float,
    extras: list[tuple[str, float, float]],
) -> None:
    details: list[BillDetail] = []
    details.append(BillDetail(
        bill_id=bill.bill_id, type="ROOM",
        description=f"Tiền phòng tháng {month}",
        quantity=1, unit_price=room_price, amount=room_price,
    ))
    if elec_usage:
        details.append(BillDetail(
            bill_id=bill.bill_id, type="ELECTRIC",
            description=f"Điện {elec_usage} kWh × 3.500đ",
            quantity=elec_usage, unit_price=3500, amount=elec_usage * 3500,
        ))
    if water_usage:
        details.append(BillDetail(
            bill_id=bill.bill_id, type="WATER",
            description=f"Nước {water_usage} m³ × 15.000đ",
            quantity=water_usage, unit_price=15000, amount=water_usage * 15000,
        ))
    for name, qty, unit in extras:
        details.append(BillDetail(
            bill_id=bill.bill_id, type="SERVICE",
            description=name, quantity=qty, unit_price=unit, amount=qty * unit,
        ))
    bill.total_amount = sum(d.amount for d in details)
    for d in details:
        db.add(d)


def _apply_tax(bill: Bill, tax_mode: str) -> None:
    """Fill subtotal_amount / vat_amount based on contract tax_mode.

    LANDLORD_BEARS    → subtotal=total, vat=0 (landlord khai thuế).
    TENANT_PASSTHROUGH → subtotal=total, vat=5%×subtotal, total=subtotal+vat.
    """
    if tax_mode == "TENANT_PASSTHROUGH":
        subtotal = bill.total_amount
        vat = round(subtotal * 0.05)
        bill.subtotal_amount = subtotal
        bill.vat_amount = vat
        bill.total_amount = subtotal + vat
    else:
        bill.subtotal_amount = bill.total_amount
        bill.vat_amount = 0


def _sign_invoice(bill: Bill, landlord_account_id: int, cert_serial: str,
                  symbol: str, no: str) -> None:
    """Mark bill as e-invoice signed (signature_status=1)."""
    bill.signature_status = 1
    bill.invoice_no = no
    bill.invoice_symbol = symbol
    bill.xml_content = (
        f"<Invoice><GeneralInvoiceInfo><InvoiceSymbol>{symbol}</InvoiceSymbol>"
        f"<InvoiceNumber>{no}</InvoiceNumber></GeneralInvoiceInfo>"
        f"<TotalAmount>{bill.total_amount}</TotalAmount></Invoice>"
    )
    bill.xml_hash = sha256_str(bill.xml_content)
    bill.signed_at = NOW - timedelta(days=3)
    bill.signer_id = landlord_account_id
    bill.signer_cert_serial = cert_serial
    bill.version = 2


def _cancel_invoice(bill: Bill, landlord_account_id: int, cert_serial: str,
                    symbol: str, no: str) -> None:
    """Cancelled e-invoice (signature_status=2) — keeps invoice_no for audit."""
    bill.signature_status = 2
    bill.invoice_no = no
    bill.invoice_symbol = symbol
    bill.xml_content = "<CancelledInvoice/>"
    bill.xml_hash = sha256_str(bill.xml_content)
    bill.signed_at = NOW - timedelta(days=5)
    bill.signer_id = landlord_account_id
    bill.signer_cert_serial = cert_serial


async def seed_bills_and_payments(
    db: AsyncSession,
    contracts: dict[str, Contract],
    rooms: dict[str, Room],
    landlord_account_id: int,
    cert_serial: str,
    customers: dict[str, Customer] | None = None,
) -> None:
    landlord_id = landlord_account_id
    print("  Seeding Bills + BillDetails + Payments (paid/unpaid/overdue, "
          "signature_status 0/1/2)...")

    customers_lookup = {k: c.customer_id for k, c in customers.items()} if customers else {}

    # Convenient room price lookup
    price_p201 = int(rooms["P201"].price)
    price_p202 = int(rooms["P202"].price)
    price_p301 = int(rooms["P301"].price)
    price_p302 = int(rooms["P302"].price)

    bills_for_tax: list[tuple[Bill, str]] = []  # (bill, tax_mode)

    # ── P201 / active_p201 — LANDLORD_BEARS ──
    b_p201_jan = _make_bill(contracts["active_p201"].contract_id, 1, 2026,
                             date(2026, 1, 10), paid=1, landlord_id=landlord_id)
    b_p201_feb = _make_bill(contracts["active_p201"].contract_id, 2, 2026,
                             date(2026, 2, 10), paid=1, landlord_id=landlord_id)
    b_p201_mar = _make_bill(contracts["active_p201"].contract_id, 3, 2026,
                             ahead(days=7), paid=0, landlord_id=landlord_id)
    for b in (b_p201_jan, b_p201_feb, b_p201_mar):
        db.add(b)
    await db.flush()
    _add_details(db, b_p201_jan, price_p201, 1, 140, 14,
                 [("Internet", 1, 150000), ("Phí vệ sinh", 1, 50000)])
    _add_details(db, b_p201_feb, price_p201, 2, 145, 15,
                 [("Internet", 1, 150000), ("Phí vệ sinh", 1, 50000)])
    _add_details(db, b_p201_mar, price_p201, 3, 147, 15,
                 [("Internet", 1, 150000), ("Phí vệ sinh", 1, 50000)])
    bills_for_tax += [(b_p201_jan, "LANDLORD_BEARS"),
                       (b_p201_feb, "LANDLORD_BEARS"),
                       (b_p201_mar, "LANDLORD_BEARS")]

    # ── P202 / active_p202 — TENANT_PASSTHROUGH ──
    b_p202_jan = _make_bill(contracts["active_p202"].contract_id, 1, 2026,
                             date(2026, 1, 10), paid=1, landlord_id=landlord_id)
    b_p202_feb = _make_bill(contracts["active_p202"].contract_id, 2, 2026,
                             date(2026, 2, 10), paid=0, landlord_id=landlord_id)  # OVERDUE
    b_p202_mar = _make_bill(contracts["active_p202"].contract_id, 3, 2026,
                             ahead(days=5), paid=0, landlord_id=landlord_id)
    for b in (b_p202_jan, b_p202_feb, b_p202_mar):
        db.add(b)
    await db.flush()
    _add_details(db, b_p202_jan, price_p202, 1, 165, 17,
                 [("Internet", 1, 150000), ("Giữ xe máy", 1, 100000)])
    _add_details(db, b_p202_feb, price_p202, 2, 165, 17,
                 [("Internet", 1, 150000), ("Giữ xe máy", 1, 100000)])
    _add_details(db, b_p202_mar, price_p202, 3, 168, 18,
                 [("Internet", 1, 150000), ("Giữ xe máy", 1, 100000)])
    bills_for_tax += [(b_p202_jan, "TENANT_PASSTHROUGH"),
                       (b_p202_feb, "TENANT_PASSTHROUGH"),
                       (b_p202_mar, "TENANT_PASSTHROUGH")]

    # ── P301 / active_p301 — expiring contract ──
    b_p301_feb = _make_bill(contracts["active_p301"].contract_id, 2, 2026,
                             date(2026, 2, 10), paid=1, landlord_id=landlord_id)
    b_p301_mar = _make_bill(contracts["active_p301"].contract_id, 3, 2026,
                             ahead(days=5), paid=0, landlord_id=landlord_id)
    for b in (b_p301_feb, b_p301_mar):
        db.add(b)
    await db.flush()
    _add_details(db, b_p301_feb, price_p301, 2, 180, 18,
                 [("Phí vệ sinh", 1, 50000)])
    _add_details(db, b_p301_mar, price_p301, 3, 185, 19,
                 [("Phí vệ sinh", 1, 50000)])
    bills_for_tax += [(b_p301_feb, "LANDLORD_BEARS"),
                       (b_p301_mar, "LANDLORD_BEARS")]

    # ── P302 / active_p302 — locked-tenant contract ──
    b_p302_feb = _make_bill(contracts["active_p302"].contract_id, 2, 2026,
                             date(2026, 2, 10), paid=1, landlord_id=landlord_id)
    b_p302_mar = _make_bill(contracts["active_p302"].contract_id, 3, 2026,
                             ahead(days=5), paid=0, landlord_id=landlord_id)
    for b in (b_p302_feb, b_p302_mar):
        db.add(b)
    await db.flush()
    _add_details(db, b_p302_feb, price_p302, 2, 130, 13, [])
    _add_details(db, b_p302_mar, price_p302, 3, 132, 14, [])
    bills_for_tax += [(b_p302_feb, "LANDLORD_BEARS"),
                       (b_p302_mar, "LANDLORD_BEARS")]

    # ── P501 outstanding legacy bill (import_origin='OUTSTANDING_LEGACY') ──
    b_p501_outstanding = _make_bill(
        contracts["legacy_p501"].contract_id, 4, 2026,
        date(2026, 4, 30), paid=0, landlord_id=landlord_id,
    )
    b_p501_outstanding.import_origin = "OUTSTANDING_LEGACY"
    db.add(b_p501_outstanding)
    await db.flush()
    db.add(BillDetail(
        bill_id=b_p501_outstanding.bill_id, type="ROOM",
        description="Công nợ tháng 4/2026 chuyển sang từ chủ trọ cũ",
        quantity=1, unit_price=2_800_000, amount=2_800_000,
    ))
    b_p501_outstanding.total_amount = 2_800_000
    b_p501_outstanding.subtotal_amount = 2_800_000
    b_p501_outstanding.vat_amount = 0

    # Apply tax_mode (subtotal/vat/total)
    for bill, mode in bills_for_tax:
        _apply_tax(bill, mode)
    await db.flush()

    # ── E-invoice signing variants ────────────────────────────────────────────
    # signature_status=1 (signed) — P201 Jan + P202 Jan
    _sign_invoice(b_p201_jan, landlord_account_id, cert_serial,
                  symbol="1C26TVA", no="00000001")
    _sign_invoice(b_p202_jan, landlord_account_id, cert_serial,
                  symbol="1C26TVA", no="00000002")
    # signature_status=2 (cancelled) — P301 Feb (mistakenly issued, then cancelled)
    _cancel_invoice(b_p301_feb, landlord_account_id, cert_serial,
                    symbol="1C26TVA", no="00000003")
    # All other bills remain signature_status=0 (unsigned)

    await db.flush()

    # ── Payments ──────────────────────────────────────────────────────────────
    paid_bills = [
        (b_p201_jan, "Chuyển khoản"),
        (b_p201_feb, "Chuyển khoản"),
        (b_p202_jan, "QR Code"),
        (b_p301_feb, "Tiền mặt"),
        (b_p302_feb, "Chuyển khoản"),
    ]
    for bill, method in paid_bills:
        db.add(Payment(
            landlord_account_id=landlord_id,
            bill_id=bill.bill_id,
            amount_paid=bill.total_amount,
            payment_method=method,
            status=1,
            transaction_ref=f"TXN{bill.bill_id:04d}OK",
            note=f"Thanh toán bằng {method}",
        ))

    # Pending payment attempt for overdue P202 Feb (status=0, QR webhook race)
    db.add(Payment(
        landlord_account_id=landlord_id,
        bill_id=b_p202_feb.bill_id,
        amount_paid=b_p202_feb.total_amount,
        payment_method="QR Code",
        status=0,
        transaction_ref="TXN_PENDING_P202",
        note="Giao dịch QR đang chờ webhook xác nhận",
    ))
    # Cash partial deposit for P201 Mar (status=0)
    db.add(Payment(
        landlord_account_id=landlord_id,
        bill_id=b_p201_mar.bill_id,
        amount_paid=500_000,
        payment_method="Tiền mặt",
        status=0,
        note="Đặt cọc trước 500.000đ, chưa đủ",
    ))
    # Full cash payment for P301 Mar awaiting landlord confirmation (status=0)
    db.add(Payment(
        landlord_account_id=landlord_id,
        bill_id=b_p301_mar.bill_id,
        amount_paid=b_p301_mar.total_amount,
        payment_method="Tiền mặt",
        status=0,
        note="Khách thuê đã đưa tiền mặt, chờ chủ trọ xác nhận",
    ))
    # Cash full payment for P302 Mar awaiting confirmation (status=0)
    db.add(Payment(
        landlord_account_id=landlord_id,
        bill_id=b_p302_mar.bill_id,
        amount_paid=b_p302_mar.total_amount,
        payment_method="Tiền mặt",
        status=0,
        note="Tiền mặt P302 tháng 3, chờ xác nhận",
    ))

    # ── Deposit legacy payments (bill_id=NULL, payment_origin='DEPOSIT_LEGACY') ──
    db.add(Payment(
        landlord_account_id=landlord_id,
        bill_id=None,
        customer_id=customers_lookup.get("hai"),
        amount_paid=3_800_000,
        payment_method="Tiền mặt",
        status=1,
        payment_origin="DEPOSIT_LEGACY",
        note="Tiền cọc P501 đã thu khi onboarding (legacy)",
    ))
    db.add(Payment(
        landlord_account_id=landlord_id,
        bill_id=None,
        customer_id=customers_lookup.get("khanh"),
        amount_paid=4_200_000,
        payment_method="Tiền mặt",
        status=1,
        payment_origin="DEPOSIT_LEGACY",
        note="Tiền cọc P502 đã thu khi onboarding (legacy CSV)",
    ))


async def seed_residence(
    db: AsyncSession,
    rooms: dict[str, Room],
    contracts: dict[str, Contract],
    customers: dict[str, Customer],
    landlord_account_id: int,
) -> None:
    print("  Seeding Residence Declarations (DRAFT / SUBMITTED / CONFIRMED)...")

    # P201 — DRAFT, two occupants (multi-tenant)
    decl_draft = ResidenceDeclaration(
        room_id=rooms["P201"].room_id,
        contract_id=contracts["active_p201"].contract_id,
        landlord_account_id=landlord_account_id,
        status="DRAFT",
        expires_at=ahead(months=12),
        notes="Đăng ký tạm trú 12 tháng cho phòng P201",
    )
    db.add(decl_draft)
    await db.flush()
    db.add(ResidenceOccupant(
        declaration_id=decl_draft.declaration_id,
        customer_id=customers["an"].customer_id,
        relationship_to_host="THUÊ",
        already_registered_elsewhere=False,
    ))
    db.add(ResidenceOccupant(
        declaration_id=decl_draft.declaration_id,
        customer_id=customers["dung"].customer_id,
        relationship_to_host="THUÊ",
        already_registered_elsewhere=False,
    ))

    # P202 — SUBMITTED (PDF path stored, file may not exist on disk)
    decl_submitted = ResidenceDeclaration(
        room_id=rooms["P202"].room_id,
        contract_id=contracts["active_p202"].contract_id,
        landlord_account_id=landlord_account_id,
        status="SUBMITTED",
        submitted_at=NOW - timedelta(days=4),
        expires_at=ahead(months=12),
        ct01_pdf_path="ct01/CT01_seed_p202.pdf",
        notes="Đã nộp tờ khai cho phường",
    )
    db.add(decl_submitted)
    await db.flush()
    db.add(ResidenceOccupant(
        declaration_id=decl_submitted.declaration_id,
        customer_id=customers["binh"].customer_id,
        relationship_to_host="THUÊ",
        already_registered_elsewhere=False,
    ))

    # P301 — CONFIRMED (đã được công an xác nhận)
    decl_confirmed = ResidenceDeclaration(
        room_id=rooms["P301"].room_id,
        contract_id=contracts["active_p301"].contract_id,
        landlord_account_id=landlord_account_id,
        status="CONFIRMED",
        submitted_at=NOW - timedelta(days=8),
        expires_at=ahead(months=11),
        ct01_pdf_path="ct01/CT01_seed_p301.pdf",
        notes="Đã được xác nhận tại Công an phường",
    )
    db.add(decl_confirmed)
    await db.flush()
    db.add(ResidenceOccupant(
        declaration_id=decl_confirmed.declaration_id,
        customer_id=customers["cuong"].customer_id,
        relationship_to_host="THUÊ",
        already_registered_elsewhere=True,
        registration_confirmed_at=NOW - timedelta(days=6),
        confirmation_note="Đã có hộ khẩu thường trú tại Đà Nẵng",
    ))
    # P302 has NO declaration on purpose → /customers shows "Tạo tờ khai"

    # P103 historical — EXPIRED (past contract, declaration's expires_at is in
    # the past) — UI badge variant: EXPIRED
    decl_expired = ResidenceDeclaration(
        room_id=rooms["P103"].room_id,
        contract_id=contracts["ended"].contract_id,
        landlord_account_id=landlord_account_id,
        status="EXPIRED",
        submitted_at=NOW - timedelta(days=400),
        expires_at=ago(months=2),
        ct01_pdf_path="ct01/CT01_seed_p103_expired.pdf",
        notes="Tờ khai đã hết hạn theo HĐ P103",
    )
    db.add(decl_expired)
    await db.flush()
    db.add(ResidenceOccupant(
        declaration_id=decl_expired.declaration_id,
        customer_id=customers["dung"].customer_id,
        relationship_to_host="THUÊ",
        already_registered_elsewhere=False,
    ))


async def seed_iot_devices(
    db: AsyncSession,
    rooms: dict[str, Room],
    landlord_id: int,
) -> None:
    print("  Seeding IoT device mappings...")
    db.add(IotDeviceMapModel(
        landlord_account_id=landlord_id,
        device_id="iot-meter-p201", room_id=rooms["P201"].room_id,
        label="Công tơ điện+nước P201", is_active=True,
    ))
    db.add(IotDeviceMapModel(
        landlord_account_id=landlord_id,
        device_id="iot-meter-p202", room_id=rooms["P202"].room_id,
        label="Công tơ điện+nước P202", is_active=True,
    ))
    # Inactive (formerly assigned to P301, decommissioned) — UI shows greyed row
    db.add(IotDeviceMapModel(
        landlord_account_id=landlord_id,
        device_id="iot-meter-old01", room_id=rooms["P301"].room_id,
        label="Cũ — đã thay thiết bị mới", is_active=False,
    ))


async def seed_onboarding_sessions(
    db: AsyncSession,
    landlord_account_id: int,
) -> None:
    """3 wizard session states: IN_PROGRESS (mid-wizard), COMMITTED (done), CANCELLED."""
    print("  Seeding OnboardingSessions (IN_PROGRESS / COMMITTED / CANCELLED)...")

    # IN_PROGRESS — landlord stopped at step 3 (tenants), can resume
    db.add(OnboardingSession(
        landlord_account_id=landlord_account_id,
        current_step=3,
        payload={
            "rooms": [
                {"room_number": "P601", "price": 3_500_000, "area": 19.0, "status": 1},
                {"room_number": "P602", "price": 3_500_000, "area": 19.0, "status": 0},
            ],
            "services": [],
            "tenants": [
                {"room_number": "P601", "full_name": "", "phone": "", "cccd": ""},
            ],
        },
        status="IN_PROGRESS",
    ))

    # COMMITTED — the wizard that created P501/P502 above
    db.add(OnboardingSession(
        landlord_account_id=landlord_account_id,
        current_step=5,
        payload={
            "rooms": [
                {"room_number": "P501", "price": 3_800_000, "area": 21.0, "status": 1},
                {"room_number": "P502", "price": 4_200_000, "area": 23.0, "status": 1},
            ],
            "services": [],
            "tenants": [
                {"room_number": "P501", "full_name": "Bùi Văn Hải",
                 "phone": "0911223344", "cccd": "079999999991"},
                {"room_number": "P502", "full_name": "Đặng Thị Khánh",
                 "phone": "0922334455", "cccd": "079999999992"},
            ],
            "contracts": [
                {"room_number": "P501", "import_mode": "LEGACY_PAPER",
                 "start_date": "2025-08-01", "end_date": "2026-08-01",
                 "deposit": 3_800_000, "legacy_paper_url": "uploads/contracts/legacy/p501_paper.pdf"},
                {"room_number": "P502", "import_mode": "LEGACY_PAPER",
                 "start_date": "2025-06-01", "end_date": "2026-06-01",
                 "deposit": 4_200_000, "legacy_paper_url": None},
            ],
            "baselines": [
                {"room_number": "P501", "month": 3, "year": 2026,
                 "electric_start": 2500, "water_start": 400},
                {"room_number": "P502", "month": 3, "year": 2026,
                 "electric_start": 1800, "water_start": 320},
            ],
            "outstanding": [
                {"room_number": "P501", "month": 4, "year": 2026,
                 "total_amount": 2_800_000,
                 "description": "Nợ tháng 4 từ chủ trọ cũ"},
            ],
            "deposits": [
                {"room_number": "P501", "amount": 3_800_000, "paid_at": "2025-08-01T00:00:00"},
                {"room_number": "P502", "amount": 4_200_000, "paid_at": "2025-06-01T00:00:00"},
            ],
        },
        status="COMMITTED",
    ))

    # CANCELLED — landlord started wizard then abandoned
    db.add(OnboardingSession(
        landlord_account_id=landlord_account_id,
        current_step=2,
        payload={
            "rooms": [
                {"room_number": "X999", "price": 0, "area": 0, "status": 0},
            ],
        },
        status="CANCELLED",
    ))


async def seed_requests(
    db: AsyncSession,
    rooms: dict[str, Room],
    customers: dict[str, Customer],
    landlord_id: int,
) -> None:
    print("  Seeding Requests (status 0/1/2 + with/without response)...")
    def _req(**kw):
        return Request(landlord_account_id=landlord_id, **kw)
    requests = [
        # status=0 Pending
        _req(
            customer_id=customers["an"].customer_id,
            room_id=rooms["P201"].room_id,
            content="Vòi nước trong nhà vệ sinh bị rỉ, xin chủ trọ kiểm tra "
                    "và sửa chữa sớm.",
            status=0,
        ),
        _req(
            customer_id=customers["binh"].customer_id,
            room_id=rooms["P202"].room_id,
            content="Bóng đèn hành lang tầng 2 bị hỏng, đề nghị thay mới.",
            status=0,
        ),
        # status=1 Processing — w/ response
        _req(
            customer_id=customers["cuong"].customer_id,
            room_id=rooms["P301"].room_id,
            content="Điều hoà không lạnh, kỹ thuật đang kiểm tra.",
            status=1,
            response="Đã liên hệ thợ, sẽ đến sửa vào thứ 7 tuần này.",
        ),
        # status=2 Completed — w/ response
        _req(
            customer_id=customers["an"].customer_id,
            room_id=rooms["P201"].room_id,
            content="Khoá cửa phòng bị hỏng, không mở được.",
            status=2,
            response="Đã thay khoá mới. Khách nhận chìa khoá ngày 15/02/2026.",
        ),
        _req(
            customer_id=customers["phuong"].customer_id,
            room_id=rooms["P302"].room_id,
            content="Ổ cắm điện trong phòng không có điện.",
            status=2,
            response="Đã sửa xong, aptomat bị nhảy do quá tải.",
        ),
    ]
    for req in requests:
        db.add(req)


async def seed_notifications(
    db: AsyncSession,
    accs: dict[str, Account],
    bills_lookup: dict[str, int] | None,
    contract_p301_id: int,
    room_p301_id: int,
) -> None:
    print("  Seeding Notifications (types 0–4, read/unread variants)...")
    landlord_id = accs["landlord"].account_id

    def _n(**kw):
        return Notification(landlord_account_id=landlord_id, **kw)

    # type=0 General — broadcast
    for tenant_key in ("an", "binh", "cuong"):
        db.add(_n(
            sender_id=landlord_id,
            receiver_id=accs[tenant_key].account_id,
            title="Thông báo lịch cúp điện",
            content="Ngày 10/04/2026 từ 8h–12h sẽ cúp điện để bảo trì. "
                    "Xin thông cảm.",
            type=0,
            is_read=(tenant_key == "binh"),  # binh đã đọc
        ))

    # type=1 Bill — system reminder
    db.add(_n(
        sender_id=None,
        receiver_id=accs["binh"].account_id,
        title="Nhắc nhở: Hóa đơn tháng 2/2026 chưa thanh toán",
        content="Hóa đơn tháng 2/2026 đã quá hạn thanh toán. Vui lòng "
                "thanh toán sớm để tránh phát sinh phí.",
        type=1,
        reference_id=(bills_lookup or {}).get("p202_feb"),
        is_read=False,
    ))
    db.add(_n(
        sender_id=None,
        receiver_id=accs["an"].account_id,
        title="Hóa đơn tháng 3/2026 đã được tạo",
        content=f"Hóa đơn tháng 3/2026 đã sẵn sàng. Hạn thanh toán: "
                f"{ahead(days=7)}.",
        type=1,
        reference_id=(bills_lookup or {}).get("p201_mar"),
        is_read=True,
    ))

    # type=2 Contract — expiry warning
    db.add(_n(
        sender_id=None,
        receiver_id=accs["cuong"].account_id,
        title="Hợp đồng phòng P301 sắp hết hạn",
        content=f"Hợp đồng phòng P301 sẽ hết hạn vào {ahead(days=25)}. "
                "Vui lòng liên hệ chủ trọ để gia hạn.",
        type=2, reference_id=contract_p301_id, is_read=False,
    ))

    # type=3 Request — status update
    db.add(_n(
        sender_id=landlord_id,
        receiver_id=accs["cuong"].account_id,
        title="Yêu cầu của bạn đang được xử lý",
        content="Chúng tôi đã tiếp nhận yêu cầu sửa điều hoà. Kỹ thuật sẽ "
                "đến kiểm tra vào thứ 7.",
        type=3, is_read=True,
    ))
    db.add(_n(
        sender_id=landlord_id,
        receiver_id=accs["an"].account_id,
        title="Yêu cầu của bạn đã hoàn thành",
        content="Khoá cửa phòng P201 đã được thay mới. Vui lòng đến văn phòng "
                "nhận chìa khoá.",
        type=3, is_read=True,
    ))

    # type=4 IoT alert — only landlord receives
    db.add(_n(
        sender_id=None,
        receiver_id=landlord_id,
        title="[Cảnh báo] Rò rỉ nước tại P301",
        content="Cảm biến phát hiện lượng nước tiêu thụ bất thường tại phòng "
                "P301. Vui lòng kiểm tra ngay.",
        type=4, reference_id=room_p301_id, is_read=False,
    ))
    db.add(_n(
        sender_id=None,
        receiver_id=landlord_id,
        title="[Cảnh báo] Mất kết nối thiết bị IoT",
        content="Thiết bị 'iot-meter-old01' đã mất kết nối > 24h. Cân nhắc tháo ánh xạ.",
        type=4, is_read=True,
    ))


async def seed_activity_logs(
    db: AsyncSession,
    accs: dict[str, Account],
    contracts: dict[str, Contract],
) -> None:
    print("  Seeding ActivityLog (variety of action / target_type)...")
    base_ip = "127.0.0.1"
    rows: list[ActivityLog] = []

    landlord_id = accs["landlord"].account_id

    def log(acc: Account | None, action: str, target_type: str | None,
            target_id: int | None, desc: str):
        rows.append(ActivityLog(
            landlord_account_id=landlord_id,
            account_id=acc.account_id if acc else None,
            username=acc.username if acc else None,
            actor_role=acc.role if acc else None,
            action=action,
            target_type=target_type,
            target_id=target_id,
            description=desc,
            ip_address=base_ip,
        ))

    log(accs["admin"], "LOGIN", "account", accs["admin"].account_id,
        "Admin đăng nhập hệ thống")
    log(accs["landlord"], "LOGIN", "account", accs["landlord"].account_id,
        "Chủ trọ đăng nhập")
    log(accs["landlord"], "CREATE_ACCOUNT", "account", accs["new"].account_id,
        "Tạo tài khoản tenant_new")
    log(accs["landlord"], "LOCK_ACCOUNT", "account", accs["phuong"].account_id,
        "Khoá tài khoản tenant_phuong vì vi phạm nội quy")
    log(accs["landlord"], "CREATE_CONTRACT", "contract",
        contracts["active_p201"].contract_id,
        "Tạo HĐ P201 cho Nguyễn Văn An")
    log(accs["landlord"], "SIGN_CONTRACT", "contract",
        contracts["active_p201"].contract_id,
        "Chủ trọ ký HĐ P201")
    log(accs["an"], "SIGN_CONTRACT", "contract",
        contracts["active_p201"].contract_id,
        "Khách An ký HĐ P201")
    log(accs["landlord"], "CREATE_BILL", "bill", None,
        "Tạo hoá đơn tháng 3/2026 cho các phòng đang thuê")
    log(accs["landlord"], "CONFIRM_PAYMENT", "payment", None,
        "Xác nhận thanh toán hoá đơn tháng 1/2026 P201")
    log(accs["an"], "CREATE_REQUEST", "request", None,
        "Khách tạo yêu cầu sửa vòi nước")
    log(accs["landlord"], "COMPLETE_REQUEST", "request", None,
        "Hoàn thành yêu cầu thay khoá P201")
    log(accs["landlord"], "UPLOAD_CERT", "landlord_certificate", None,
        "Tải lên chứng thư số (CKS) cho ký hoá đơn điện tử")
    log(accs["landlord"], "SIGN_INVOICE", "bill", None,
        "Ký hoá đơn điện tử số 00000001")
    log(accs["landlord"], "CANCEL_INVOICE", "bill", None,
        "Huỷ hoá đơn điện tử số 00000003")
    log(accs["landlord"], "CREATE_DECLARATION", "residence_declaration", None,
        "Tạo tờ khai CT01 cho P201 (DRAFT)")
    log(accs["landlord"], "SUBMIT_DECLARATION", "residence_declaration", None,
        "Nộp CT01 cho P202")
    log(accs["landlord"], "CONFIRM_DECLARATION", "residence_declaration", None,
        "Đánh dấu CT01 P301 là CONFIRMED")
    log(accs["landlord"], "ASSIGN_IOT_DEVICE", "iot_device_map", None,
        "Gán thiết bị iot-meter-p201 cho phòng P201")
    log(accs["landlord"], "UPDATE_CONFIG", "config", 1,
        "Cập nhật giá điện/nước + cấu hình ngân hàng")
    log(accs["landlord"], "UPDATE_LANDLORD_PROFILE", "landlord_profile", 1,
        "Cập nhật MST cho hoá đơn điện tử")
    log(None, "WEBHOOK_PAYMENT", "payment", None,
        "SePay webhook nhận giao dịch — không xác định người dùng")
    log(accs["landlord"], "LOGOUT", "account", accs["landlord"].account_id,
        "Đăng xuất")
    log(accs["landlord"], "START_ONBOARDING", "onboarding_session", None,
        "Bắt đầu wizard onboarding chủ trọ cũ")
    log(accs["landlord"], "COMMIT_ONBOARDING", "onboarding_session", None,
        "Hoàn tất wizard: import 2 phòng (P501, P502) + 2 hợp đồng giấy + 1 công nợ + 2 cọc")

    # Sprinkle timestamps backwards so /logs date-range filter has range
    now = NOW
    for i, row in enumerate(rows):
        row.created_date = now - timedelta(hours=i * 3)
        db.add(row)


# ── Top-level orchestrator ───────────────────────────────────────────────────

async def seed(db: AsyncSession) -> None:
    # Accounts must be flushed first so we know landlord.account_id (every
    # tenant-scoped entity below requires it as FK).
    accs = await seed_accounts(db)
    landlord_id = accs["landlord"].account_id

    scope = TenantScope(
        actor_account_id=landlord_id,
        role=ROLE_LANDLORD,
        landlord_account_id=landlord_id,
    )
    with tenant_scope_ctx(scope):
        await seed_config(db, landlord_id)
        await seed_landlord_profile(db, landlord_id)
        cert = await seed_landlord_cert(db, landlord_id)
        services = await seed_services(db, landlord_id)
        rooms = await seed_rooms(db, landlord_id)
        await seed_room_images(db, rooms)
        await seed_room_services(db, rooms, services)
        customers = await seed_customers(db, accs, landlord_id)
        contracts = await seed_contracts(db, rooms, customers, landlord_id)
        await seed_contract_signatures(db, contracts, accs, customers)
        await seed_so_dien_nuoc(db, rooms, landlord_id)

        # Bills + payments — keep references for notification reference_id
        # (rebuild lookup after seeding)
        await seed_bills_and_payments(
            db, contracts, rooms,
            landlord_account_id=landlord_id,
            cert_serial=cert.cert_serial,
            customers=customers,
        )
        # Build a small lookup: contract+month → bill_id (for notif refs)
        from sqlalchemy import select
        rows = (
            await db.execute(
                select(Bill.bill_id, Bill.contract_id, Bill.month, Bill.year)
            )
        ).all()
        bills_lookup: dict[str, int] = {}
        for bill_id, contract_id, month, year in rows:
            if (contract_id == contracts["active_p202"].contract_id
                    and month == 2 and year == 2026):
                bills_lookup["p202_feb"] = bill_id
            if (contract_id == contracts["active_p201"].contract_id
                    and month == 3 and year == 2026):
                bills_lookup["p201_mar"] = bill_id

        await seed_residence(
            db, rooms, contracts, customers,
            landlord_account_id=landlord_id,
        )
        await seed_iot_devices(db, rooms, landlord_id)
        await seed_onboarding_sessions(db, landlord_account_id=landlord_id)
        await seed_requests(db, rooms, customers, landlord_id)
        await seed_notifications(
            db, accs, bills_lookup,
            contract_p301_id=contracts["active_p301"].contract_id,
            room_p301_id=rooms["P301"].room_id,
        )
        await seed_activity_logs(db, accs, contracts)

        await db.commit()


# ── Main ─────────────────────────────────────────────────────────────────────

async def main() -> None:
    # Ensure UTF-8 stdout so Vietnamese diacritics in summary don't crash
    # Windows cp1252 console (cosmetic only — data already committed by then).
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    print("=" * 64)
    print("QuanLyTro — Seed Script (full UI-state coverage)")
    print("=" * 64)
    print()
    print("WARNING: This will DELETE all existing data!")

    if "--yes" not in sys.argv:
        confirm = input("Type 'yes' to continue: ").strip().lower()
        if confirm != "yes":
            print("Aborted.")
            return

    print()
    print("Creating tables...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("Tables ready.")
    print()

    async with async_session() as db:
        await clear_all(db)
        print()
        print("Inserting test data...")
        await seed(db)

    print()
    print("=" * 64)
    print("Seed complete!")
    print()
    print("Test accounts:")
    print(f"  {'Role':<10} {'Username':<16} {'Password':<18} Notes")
    print(f"  {'-'*10} {'-'*16} {'-'*18} {'-'*40}")
    print(f"  {'Admin':<10} {'admin':<16} {'Admin@123456':<18} Active")
    print(f"  {'Landlord':<10} {'landlord':<16} {'Landlord@123456':<18} Active")
    print(f"  {'Tenant':<10} {'tenant_an':<16} {'Tenant@123456':<18} "
          "Active — P201 (multi-tenant)")
    print(f"  {'Tenant':<10} {'tenant_binh':<16} {'Tenant@123456':<18} "
          "Active — P202 (overdue + VAT passthrough)")
    print(f"  {'Tenant':<10} {'tenant_cuong':<16} {'Tenant@123456':<18} "
          "Active — P301 (expiring 25d)")
    print(f"  {'Tenant':<10} {'tenant_phuong':<16} {'Tenant@123456':<18} "
          "Locked — P302")
    print(f"  {'Tenant':<10} {'tenant_giang':<16} {'Tenant@123456':<18} "
          "Active — no contract (notif picker)")
    print(f"  {'Tenant':<10} {'tenant_new':<16} {'Tenant@123456':<18} "
          "must_change_password=1 (forced)")
    print(f"  {'Tenant':<10} {'tenant_hai':<16} {'Tenant@123456':<18} "
          "Active — P501 (legacy import, must change pw)")
    print(f"  {'Tenant':<10} {'tenant_khanh':<16} {'Tenant@123456':<18} "
          "Active — P502 (legacy CSV, must change pw)")
    print()
    print("Rooms (status=0 Empty / 1 Rented / 2 Maintenance):")
    print("  P101/P102/P103/P104  Empty")
    print("  P201 (multi)  P202 (passthrough)  P301 (expiring)  P302 (locked)")
    print("  P401 / P402  Maintenance")
    print("  P501 / P502  Rented (legacy onboarding — WIZARD/CSV)")
    print()
    print("Contracts: status 0/1/2/3/4 + tax_mode LANDLORD_BEARS / TENANT_PASSTHROUGH")
    print("           + 2 LEGACY_PAPER contracts (P501/P502, content_hash=NULL)")
    print("Bills:     paid 0/1, signature_status 0 (none) / 1 (signed) / 2 (cancelled)")
    print("Payments:  status 0 (pending) / 1 (success), methods CK / TM / QR")
    print("Requests:  status 0 / 1 / 2 (with + without response)")
    print("Notifs:    types 0–4, both is_read variants")
    print("Utilities: source MANUAL + IOT, CONFIRMED + 1 PENDING_CONFIRM (P301 Mar)")
    print("           + LEGACY_BASELINE for P501/P502 (start==end, no usage)")
    print("CT01:      DRAFT (P201) / SUBMITTED (P202) / CONFIRMED (P301) / none (P302)")
    print("IoT:       2 active mappings + 1 inactive")
    print("Cert:      uploaded for landlord (signs invoices 00000001/2/3)")
    print("Logs:      ~24 rows spanning many actions/target_types")
    print()
    print("Onboarding sessions: 1 IN_PROGRESS (resume P601/P602) / 1 COMMITTED (P501+P502) / 1 CANCELLED")
    print("Legacy bills:        OUTSTANDING_LEGACY for P501 (cannot be e-signed)")
    print("Legacy payments:     DEPOSIT_LEGACY for P501+P502 (bill_id=NULL)")
    print()
    print("Tax (VN 2026):")
    print("  Mã ngành 55203 (Nhà trọ, phòng trọ) · Ngưỡng 500tr/năm · GTGT 5% · TNCN 2% · pit_basis=EXCESS")
    print("  P202 contract = TENANT_PASSTHROUGH (bill có VAT 5%)")
    print("  Other contracts = LANDLORD_BEARS")
    print("=" * 64)

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
