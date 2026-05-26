"""Contract domain entity with lifecycle methods and new signing statuses."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import date

from app.domain.exceptions import DomainError
from app.domain.events.contract_events import (
    ContractCreated,
    ContractRenewed,
    ContractSigned,
    ContractTerminated,
    ContractCancelled,
)


@dataclass
class Contract:
    contract_id: int | None
    customer_id: int
    room_id: int
    start_date: date
    end_date: date
    deposit: float
    landlord_account_id: int | None = None
    status: int = 0  # 0=Draft
    note: str | None = None
    tax_mode: str = "LANDLORD_BEARS"  # LANDLORD_BEARS | TENANT_PASSTHROUGH
    content_hash: str | None = None  # SHA256 hex (64) — frozen at landlord_sign
    version: int = 1  # bumped on renew
    max_debt_months: int = 0
    landlord_signed_at: object = None
    import_mode: str | None = None
    legacy_paper_url: str | None = None
    imported_at: object = None
    created_date: object = None
    updated_date: object = None
    events: list = field(default_factory=list, repr=False)

    # New status codes (with signing flow)
    STATUS_DRAFT = 0
    STATUS_LANDLORD_SIGNED = 1
    STATUS_ACTIVE = 2
    STATUS_ENDED = 3
    STATUS_CANCELLED = 4

    TAX_MODE_LANDLORD = "LANDLORD_BEARS"
    TAX_MODE_PASSTHROUGH = "TENANT_PASSTHROUGH"

    IMPORT_MODE_LEGACY = "LEGACY_PAPER"
    IMPORT_MODE_DIGITAL = "DIGITAL"

    def __post_init__(self):
        if self.end_date <= self.start_date:
            raise DomainError("end_date must be after start_date")

    def terminate(self):
        if self.status != self.STATUS_ACTIVE:
            raise DomainError("Can only terminate active contracts")
        self.status = self.STATUS_ENDED
        self.events.append(ContractTerminated(contract_id=self.contract_id))

    def cancel(self):
        if self.status in (self.STATUS_ENDED, self.STATUS_CANCELLED):
            raise DomainError("Contract is already ended or cancelled")
        self.status = self.STATUS_CANCELLED
        self.events.append(ContractCancelled(contract_id=self.contract_id))

    def renew(self, new_end_date: date, new_price: float | None = None) -> float | None:
        if self.status != self.STATUS_ACTIVE:
            raise DomainError("Can only renew active contracts")
        if new_end_date <= self.end_date:
            raise DomainError("New end date must be after current end date")
        self.end_date = new_end_date
        self.events.append(ContractRenewed(contract_id=self.contract_id))
        return new_price

    def compute_content_hash(self) -> str:
        """SHA256 of normalized JSON of legally-binding fields.

        Hash is the cryptographic fingerprint of the contract's terms at the moment
        it was signed. Recomputing it later and comparing to ``content_hash`` proves
        the stored row has not been mutated — required for civil-law dispute evidence.
        """
        payload = {
            "contract_id": self.contract_id,
            "customer_id": self.customer_id,
            "room_id": self.room_id,
            "start_date": str(self.start_date),
            "end_date": str(self.end_date),
            "deposit": self.deposit,
            "note": self.note or "",
            "tax_mode": self.tax_mode,
            "version": self.version,
        }
        canon = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        return hashlib.sha256(canon.encode("utf-8")).hexdigest()

    def landlord_sign(self):
        if self.import_mode == self.IMPORT_MODE_LEGACY:
            raise DomainError("Hợp đồng legacy đã ACTIVE, không cần ký số")
        if self.status != self.STATUS_DRAFT:
            raise DomainError("Contract must be in Draft status for landlord to sign")
        self.status = self.STATUS_LANDLORD_SIGNED
        self.content_hash = self.compute_content_hash()

    def tenant_sign(self):
        if self.status != self.STATUS_LANDLORD_SIGNED:
            raise DomainError("Landlord must sign before tenant")
        self.status = self.STATUS_ACTIVE
        self.events.append(ContractSigned(contract_id=self.contract_id))

    def is_active(self) -> bool:
        return self.status == self.STATUS_ACTIVE

    def is_signable_by_landlord(self) -> bool:
        return self.status == self.STATUS_DRAFT

    def is_signable_by_tenant(self) -> bool:
        return self.status == self.STATUS_LANDLORD_SIGNED

    def effective_end_date(self) -> date:
        """End date plus the landlord-configured debt grace period (months).
        Used by auto-expire cron — contract only released after grace passes."""
        months = max(0, int(self.max_debt_months or 0))
        if months == 0:
            return self.end_date
        # Naive month-add: bump month/year then clamp day for short months.
        year = self.end_date.year + (self.end_date.month - 1 + months) // 12
        month = (self.end_date.month - 1 + months) % 12 + 1
        # Day clamp for "31 -> Feb 28/29" etc.
        day = self.end_date.day
        while True:
            try:
                return self.end_date.replace(year=year, month=month, day=day)
            except ValueError:
                day -= 1
                if day < 1:
                    raise

    def is_expired(self, as_of: date | None = None) -> bool:
        ref = as_of or date.today()
        return self.status == self.STATUS_ACTIVE and self.effective_end_date() < ref

    def days_until_expiry(self, as_of: date | None = None) -> int:
        ref = as_of or date.today()
        return (self.effective_end_date() - ref).days

    @classmethod
    def import_legacy(
        cls,
        *,
        customer_id: int,
        room_id: int,
        start_date: date,
        end_date: date,
        deposit: float,
        legacy_paper_url: str | None = None,
        note: str | None = None,
        tax_mode: str = "LANDLORD_BEARS",
    ) -> "Contract":
        from datetime import datetime
        c = cls(
            contract_id=None,
            customer_id=customer_id,
            room_id=room_id,
            start_date=start_date,
            end_date=end_date,
            deposit=deposit,
            status=cls.STATUS_ACTIVE,
            note=note,
            tax_mode=tax_mode,
            import_mode=cls.IMPORT_MODE_LEGACY,
            legacy_paper_url=legacy_paper_url,
            imported_at=datetime.utcnow(),
        )
        c.content_hash = None
        return c
