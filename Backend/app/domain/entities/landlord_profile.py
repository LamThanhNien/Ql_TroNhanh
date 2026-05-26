from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass
class LandlordProfile:
    id: int | None
    full_name: str
    landlord_account_id: int | None = None
    phone: str | None = None
    email: str | None = None
    cccd: str | None = None
    date_of_birth: str | None = None
    gender: str | None = None
    place_of_origin: str | None = None
    address: str | None = None
    permanent_address: str | None = None
    house_address: str | None = None
    cccd_issue_date: str | None = None
    cccd_issue_place: str | None = None
    signature_image: str | None = None
    tax_code: str | None = None
    invoice_symbol: str | None = None
    invoice_form: str | None = None
    # First-time tax declaration ("tờ khai lần đầu") — NULL = chưa khai.
    # Sau khi nộp lần đầu, các tờ khai sau là "tờ khai tiếp theo" và phải
    # reference 2 field này.
    first_declaration_date: date | None = None
    first_declaration_no: str | None = None
