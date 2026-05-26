"""SystemConfig domain entity."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class SystemConfig:
    config_id: int | None
    website_name: str | None = "Quản Lý Nhà Trọ"
    logo_url: str | None = None
    contact_phone: str | None = None
    contact_email: str | None = None
    address: str | None = None
    payment_api_key: str | None = None
    payment_secret_key: str | None = None
    payment_return_url: str | None = None
    momo_partner_code: str | None = None
    bank_short_code: str | None = None
    bank_account_number: str | None = None
    bank_account_name: str | None = None
    sepay_webhook_token: str | None = None
    electric_price: int | None = 3500
    water_price: int | None = 15000
    tax_threshold_vnd: int = 500_000_000
    tax_vat_rate: float = 0.05
    tax_pit_rate: float = 0.02
    # PIT base when annual revenue exceeds threshold:
    # "EXCESS" → pit_rate × (annual − threshold); "FULL" → pit_rate × annual.
    # See app.application.services.tax_report_service for legal interpretation notes.
    tax_pit_basis: str = "EXCESS"
    tax_business_code: str = "55203"
    meter_mode: str = "MANUAL"  # MANUAL | IOT — admin-only write
    tax_authority_name: str | None = None
    tax_authority_code: str | None = None
    tax_declaration_kind: str = "FIRST"
    tax_declaration_supplement_no: int | None = None
    tax_business_address: str | None = None
    tax_business_district: str | None = None
    tax_business_province: str | None = None
    tax_law_reference: str | None = "TT18/2026/TT-BTC + TT40/2021/TT-BTC"
    updated_date: datetime | None = None
    events: list = field(default_factory=list, repr=False)
