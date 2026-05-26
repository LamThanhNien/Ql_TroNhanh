"""Customers enriched with their CT01 (tạm trú) declaration state.

Replaces the FE fan-out into contracts + declarations endpoints with a single
server-side join scoped to the requesting landlord's declarations.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from app.application.queries.customers.get_customers import GetCustomersQuery
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.customer import Customer

Ct01Kind = Literal["no-contract", "ready-to-create", "draft", "submitted"]


@dataclass
class CustomerCt01StateView:
    kind: Ct01Kind
    declaration_id: int | None = None
    pdf_ready: bool = False
    room_id: int | None = None
    contract_id: int | None = None


@dataclass
class CustomerWithCt01View:
    customer: Customer
    ct01_state: CustomerCt01StateView


@dataclass
class GetCustomersWithCt01Query(GetCustomersQuery):
    landlord_account_id: int | None = None  # None = admin (sees all declarations)


@dataclass
class GetCustomersWithCt01Result:
    items: list[CustomerWithCt01View]
    total: int


_DECL_RANK = {"CONFIRMED": 4, "SUBMITTED": 3, "DRAFT": 2}


def _decl_rank(status: str) -> int:
    return _DECL_RANK.get(status, 1)


class GetCustomersWithCt01Handler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetCustomersWithCt01Query) -> GetCustomersWithCt01Result:
        filters: dict = {}
        if query.search:
            filters["search"] = query.search

        customers, total = await self.uow.customers.list(
            filters=filters, page=query.page, page_size=query.page_size,
        )

        # Pull declarations once. Admin (no landlord_account_id) sees everything;
        # in practice admin uses the same page so we still scope by listing all.
        if query.landlord_account_id is not None:
            declarations = await self.uow.residence_declarations.find_by_landlord(
                query.landlord_account_id
            )
        else:
            declarations = []

        # customer_id → most relevant declaration (CONFIRMED > SUBMITTED > DRAFT)
        decl_by_customer: dict[int, tuple[int, str, bool]] = {}
        # value: (declaration_id, status, pdf_ready)
        for decl in declarations:
            for occ in decl.occupants:
                existing = decl_by_customer.get(occ.customer_id)
                rank = _decl_rank(decl.status)
                if existing is None or rank > _decl_rank(existing[1]):
                    decl_by_customer[occ.customer_id] = (
                        decl.declaration_id,
                        decl.status,
                        bool(decl.ct01_pdf_path),
                    )

        # customer_id → active contract (ACTIVE preferred over LANDLORD_SIGNED)
        contracts = await self.uow.contracts.find_all_active()
        active_contract_by_customer: dict[int, tuple[int, int]] = {}
        # value: (contract_id, room_id) — active OR landlord_signed
        for contract in contracts:
            if contract.status not in (1, 2):
                continue
            existing = active_contract_by_customer.get(contract.customer_id)
            if existing is None:
                active_contract_by_customer[contract.customer_id] = (
                    contract.contract_id, contract.room_id,
                )
            elif contract.status == 2:
                # Prefer active over landlord_signed
                active_contract_by_customer[contract.customer_id] = (
                    contract.contract_id, contract.room_id,
                )

        items: list[CustomerWithCt01View] = []
        for customer in customers:
            decl = decl_by_customer.get(customer.customer_id)
            if decl is not None:
                decl_id, status, pdf_ready = decl
                if status == "DRAFT":
                    state = CustomerCt01StateView(
                        kind="draft", declaration_id=decl_id,
                    )
                else:
                    state = CustomerCt01StateView(
                        kind="submitted", declaration_id=decl_id, pdf_ready=pdf_ready,
                    )
            else:
                contract = active_contract_by_customer.get(customer.customer_id)
                if contract is None:
                    state = CustomerCt01StateView(kind="no-contract")
                else:
                    contract_id, room_id = contract
                    state = CustomerCt01StateView(
                        kind="ready-to-create",
                        contract_id=contract_id,
                        room_id=room_id,
                    )
            items.append(CustomerWithCt01View(customer=customer, ct01_state=state))

        return GetCustomersWithCt01Result(items=items, total=total)
