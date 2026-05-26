"""Residence declaration queries — get / list / tenant view."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.customer import Customer
from app.domain.entities.residence_declaration import ResidenceDeclaration
from app.domain.exceptions import NotFoundError


@dataclass
class GetDeclarationQuery:
    declaration_id: int


@dataclass
class ListDeclarationsByLandlordQuery:
    landlord_account_id: int
    room_id: int | None = None


@dataclass
class GetMyResidenceQuery:
    account_id: int


@dataclass
class OccupantView:
    occupant_id: int
    customer_id: int
    full_name: str
    cccd: str | None
    date_of_birth: str | None
    gender: str | None
    permanent_address: str | None
    relationship_to_host: str
    already_registered_elsewhere: bool
    registration_confirmed_at: str | None
    confirmation_note: str | None


@dataclass
class DeclarationView:
    declaration_id: int
    room_id: int
    room_number: str
    contract_id: int | None
    landlord_account_id: int
    status: str
    submitted_at: str | None
    expires_at: str | None
    ct01_pdf_path: str | None
    notes: str | None
    target_authority: str | None = None
    place_of_filing: str | None = None
    declaration_date: str | None = None
    occupants: list[OccupantView] = field(default_factory=list)


async def _build_view(uow: IUnitOfWork, decl: ResidenceDeclaration) -> DeclarationView:
    room = await uow.rooms.get(decl.room_id)
    occ_views: list[OccupantView] = []
    for o in decl.occupants:
        cust: Customer | None = await uow.customers.get(o.customer_id)
        if not cust:
            continue
        occ_views.append(OccupantView(
            occupant_id=o.occupant_id,
            customer_id=cust.customer_id,
            full_name=cust.full_name,
            cccd=cust.cccd,
            date_of_birth=cust.date_of_birth,
            gender=cust.gender,
            permanent_address=cust.permanent_address or cust.address,
            relationship_to_host=o.relationship_to_host,
            already_registered_elsewhere=o.already_registered_elsewhere,
            registration_confirmed_at=(
                o.registration_confirmed_at.isoformat() if o.registration_confirmed_at else None
            ),
            confirmation_note=o.confirmation_note,
        ))
    return DeclarationView(
        declaration_id=decl.declaration_id,
        room_id=decl.room_id,
        room_number=room.room_number if room else "",
        contract_id=decl.contract_id,
        landlord_account_id=decl.landlord_account_id,
        status=decl.status,
        submitted_at=decl.submitted_at.isoformat() if decl.submitted_at else None,
        expires_at=str(decl.expires_at) if decl.expires_at else None,
        ct01_pdf_path=decl.ct01_pdf_path,
        notes=decl.notes,
        target_authority=getattr(decl, "target_authority", None),
        place_of_filing=getattr(decl, "place_of_filing", None),
        declaration_date=str(decl.declaration_date) if getattr(decl, "declaration_date", None) else None,
        occupants=occ_views,
    )


class GetDeclarationHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, q: GetDeclarationQuery) -> DeclarationView:
        decl = await self.uow.residence_declarations.get_with_occupants(q.declaration_id)
        if not decl:
            raise NotFoundError("ResidenceDeclaration", q.declaration_id)
        return await _build_view(self.uow, decl)


class ListDeclarationsByLandlordHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, q: ListDeclarationsByLandlordQuery) -> list[DeclarationView]:
        decls = await self.uow.residence_declarations.find_by_landlord(q.landlord_account_id)
        if q.room_id is not None:
            decls = [d for d in decls if d.room_id == q.room_id]
        return [await _build_view(self.uow, d) for d in decls]


class GetMyResidenceHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, q: GetMyResidenceQuery) -> DeclarationView | None:
        customer = await self.uow.customers.find_by_account_id(q.account_id)
        if not customer:
            raise NotFoundError("Customer", q.account_id)
        decl = await self.uow.residence_declarations.find_active_by_customer(customer.customer_id)
        if not decl:
            return None
        return await _build_view(self.uow, decl)
