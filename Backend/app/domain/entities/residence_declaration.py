"""Residence declaration (tạm trú tạm vắng — form CT01) domain entities."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime

from app.domain.exceptions import DomainError


@dataclass
class ResidenceOccupant:
    occupant_id: int | None
    declaration_id: int | None
    customer_id: int
    relationship_to_host: str = "THUÊ"
    already_registered_elsewhere: bool = False
    registration_confirmed_at: datetime | None = None
    confirmation_note: str | None = None
    created_date: datetime | None = None
    updated_date: datetime | None = None

    REL_HOST = "CHỦ_HỘ"
    REL_TENANT = "THUÊ"
    REL_SPOUSE = "VỢ_CHỒNG"
    REL_CHILD = "CON"
    REL_OTHER = "KHÁC"

    def confirm_registered(self, note: str | None = None):
        self.already_registered_elsewhere = True
        self.registration_confirmed_at = datetime.utcnow()
        if note:
            self.confirmation_note = note


@dataclass
class ResidenceDeclaration:
    declaration_id: int | None
    room_id: int
    contract_id: int | None
    landlord_account_id: int
    status: str = "DRAFT"
    submitted_at: datetime | None = None
    expires_at: date | None = None
    ct01_pdf_path: str | None = None
    notes: str | None = None
    # CT01 form metadata (TT 66/2023/TT-BCA)
    target_authority: str | None = None  # "Kính gửi" — cơ quan công an
    place_of_filing: str | None = None   # Địa danh trên dòng "..., ngày..."
    declaration_date: date | None = None  # Ngày kê khai gốc
    created_date: datetime | None = None
    updated_date: datetime | None = None
    occupants: list[ResidenceOccupant] = field(default_factory=list)
    events: list = field(default_factory=list, repr=False)

    STATUS_DRAFT = "DRAFT"
    STATUS_SUBMITTED = "SUBMITTED"
    STATUS_CONFIRMED = "CONFIRMED"
    STATUS_EXPIRED = "EXPIRED"

    def is_draft(self) -> bool:
        return self.status == self.STATUS_DRAFT

    def can_finalize(self, min_occupants: int = 1) -> bool:
        return self.is_draft() and len(self.occupants) >= min_occupants

    def finalize(self, pdf_path: str, min_occupants: int = 1):
        if not self.can_finalize(min_occupants):
            raise DomainError(
                f"Không thể hoàn tất tờ khai: trạng thái={self.status}, "
                f"số người={len(self.occupants)}, yêu cầu tối thiểu={min_occupants}"
            )
        self.status = self.STATUS_SUBMITTED
        self.submitted_at = datetime.utcnow()
        self.ct01_pdf_path = pdf_path

    def mark_confirmed(self):
        if self.status != self.STATUS_SUBMITTED:
            raise DomainError("Chỉ có thể xác nhận tờ khai đã nộp")
        self.status = self.STATUS_CONFIRMED
