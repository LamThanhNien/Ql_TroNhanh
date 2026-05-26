"""Bill repository interface."""

from __future__ import annotations

from abc import abstractmethod
from dataclasses import dataclass, field

from app.domain.entities.bill import Bill
from app.domain.repositories.base import IRepository


@dataclass
class BillDetailRow:
    detail_id: int
    type: str | None
    description: str | None
    quantity: float | int | None
    unit_price: float | None
    amount: float | None


@dataclass
class BillWithContext:
    bill_id: int
    contract_id: int
    month: int
    year: int
    total_amount: float
    paid: int
    created_date: object | None
    due_date: object | None
    contract_label: str | None          # e.g. "HĐ #123"
    customer_name: str | None
    room_number: str | None
    details: list[BillDetailRow] = field(default_factory=list)


@dataclass
class BillRevenueRow:
    bill_id: int
    contract_id: int
    customer_id: int | None
    room_id: int
    room_number: str
    subtotal_amount: float
    vat_amount: float
    total_amount: float
    paid: int
    year: int
    month: int


@dataclass
class PublicBillSummary:
    bill_id: int
    contract_id: int
    month: int
    year: int
    total_amount: float
    due_date: object | None  # date
    paid: int
    customer_id: int
    customer_name: str | None
    room_id: int
    room_number: str
    contract_status: int


@dataclass
class PublicBillDetail:
    bill_id: int
    contract_id: int
    month: int
    year: int
    total_amount: float
    due_date: object | None
    paid: int
    customer_id: int | None
    customer_name: str | None
    customer_phone: str | None
    room_id: int | None
    room_number: str | None
    details: list[dict]
    payments: list[dict]


class IBillRepository(IRepository[Bill]):
    @abstractmethod
    async def find_unpaid(self, page: int = 1, page_size: int = 20) -> tuple[list[Bill], int]: ...

    @abstractmethod
    async def find_by_contract_month(self, contract_id: int, month: int, year: int) -> Bill | None: ...

    @abstractmethod
    async def find_overdue(self) -> list[Bill]: ...

    @abstractmethod
    async def sum_unpaid(self) -> tuple[int, float]:
        """Return (unpaid_count, unpaid_total_amount)."""
        ...

    @abstractmethod
    async def monthly_totals(self, year: int, month: int) -> tuple[float, float]:
        """Return (total_amount, paid_amount) for a given month."""
        ...

    @abstractmethod
    async def list_revenue_rows(
        self,
        *,
        year: int,
        months: tuple[int, ...] | None = None,
    ) -> list[BillRevenueRow]: ...

    @abstractmethod
    async def get_for_customer(self, bill_id: int, customer_id: int) -> "Bill | None":
        """Return the bill iff it belongs to a contract owned by the given customer."""

    @abstractmethod
    async def find_unpaid_by_contract_month(self, contract_id: int, month: int, year: int) -> "Bill | None":
        """Return the unpaid bill for (contract, month, year) or None."""

    @abstractmethod
    async def search_unpaid_by_phones(self, phone_candidates: list[str]) -> list[PublicBillSummary]: ...

    @abstractmethod
    async def get_with_details_by_phones(
        self, bill_id: int, phone_candidates: list[str]
    ) -> PublicBillDetail | None: ...

    @abstractmethod
    async def list_for_bulk_export(
        self,
        *,
        year: int,
        months: tuple[int, ...] | None = None,
    ) -> list[BillWithContext]:
        """One-query fetch of bills joined with contract/customer/room + eager details,
        ordered by (year, month, bill_id)."""

    @abstractmethod
    async def list_for_year_export(self, year: int, month: int | None = None) -> list["Bill"]:
        """Full-table dump scoped to year (+ optional month). Use only for admin export."""

    @abstractmethod
    async def list_by_customer(self, customer_id: int) -> list["Bill"]:
        """Return all bills for a customer (joining Contract), ordered by bill_id desc."""

    @abstractmethod
    async def list_by_contract(self, contract_id: int) -> list["Bill"]:
        """Return all bills for a contract, ordered newest first."""

    @abstractmethod
    async def next_invoice_no(self, invoice_symbol: str, year: int) -> str:
        """Return the next sequential invoice_no for a given (symbol, year).

        Used at sign-time. Format: 8-digit zero-padded string per TT78 convention.
        """
