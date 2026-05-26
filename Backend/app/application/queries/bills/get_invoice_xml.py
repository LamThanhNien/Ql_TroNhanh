"""Return raw signed XML bytes of a bill."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork
from app.domain.exceptions import DomainError, NotFoundError


@dataclass
class GetInvoiceXmlQuery:
    bill_id: int


@dataclass
class GetInvoiceXmlResult:
    bill_id: int
    invoice_symbol: str | None
    invoice_no: str | None
    xml: bytes


class GetInvoiceXmlHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, q: GetInvoiceXmlQuery) -> GetInvoiceXmlResult:
        bill = await self.uow.bills.get(q.bill_id)
        if not bill:
            raise NotFoundError("Bill", q.bill_id)
        if not bill.xml_content:
            raise DomainError("Hóa đơn chưa được ký số, chưa có XML")
        return GetInvoiceXmlResult(
            bill_id=bill.bill_id,
            invoice_symbol=bill.invoice_symbol,
            invoice_no=bill.invoice_no,
            xml=bill.xml_content.encode("utf-8"),
        )
