"""Residence declaration commands — create / add occupant / mark / finalize."""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date, timedelta

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.residence_declaration import ResidenceDeclaration, ResidenceOccupant
from app.domain.exceptions import DomainError, NotFoundError


# ── Commands ─────────────────────────────────────────────────────────────────

@dataclass
class CreateDeclarationCommand:
    room_id: int
    landlord_account_id: int
    contract_id: int | None = None
    notes: str | None = None
    validity_days: int = 365
    target_authority: str | None = None
    place_of_filing: str | None = None
    declaration_date: date | None = None
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


@dataclass
class AddOccupantCommand:
    declaration_id: int
    customer_id: int
    relationship_to_host: str = "THUÊ"
    already_registered_elsewhere: bool = False
    confirmation_note: str | None = None
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


@dataclass
class MarkOccupantRegisteredCommand:
    occupant_id: int
    already_registered: bool
    confirmation_note: str | None = None
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


@dataclass
class FinalizeDeclarationCommand:
    declaration_id: int
    min_occupants: int = 1
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


# ── Handlers ─────────────────────────────────────────────────────────────────

class CreateDeclarationHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: CreateDeclarationCommand) -> ResidenceDeclaration:
        room = await self.uow.rooms.get(cmd.room_id)
        if not room:
            raise NotFoundError("Room", cmd.room_id)
        entity = ResidenceDeclaration(
            declaration_id=None,
            room_id=cmd.room_id,
            contract_id=cmd.contract_id,
            landlord_account_id=cmd.landlord_account_id,
            status=ResidenceDeclaration.STATUS_DRAFT,
            expires_at=date.today() + timedelta(days=cmd.validity_days),
            notes=cmd.notes,
            target_authority=cmd.target_authority,
            place_of_filing=cmd.place_of_filing,
            declaration_date=cmd.declaration_date or date.today(),
        )
        saved = await self.uow.residence_declarations.add(entity)
        await AuditLogger(self.uow).log(
            action="CREATE_RESIDENCE_DECLARATION",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="residence_declaration", target_id=saved.declaration_id,
            description=f"Tạo tờ khai cư trú phòng #{cmd.room_id}",
        )
        await self.uow.commit()
        return saved


class AddOccupantHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: AddOccupantCommand) -> ResidenceOccupant:
        decl = await self.uow.residence_declarations.get_with_occupants(cmd.declaration_id)
        if not decl:
            raise NotFoundError("ResidenceDeclaration", cmd.declaration_id)
        if not decl.is_draft():
            raise DomainError("Chỉ có thể thêm người vào tờ khai ở trạng thái DRAFT")

        # Prevent duplicate within the same declaration.
        for existing in decl.occupants:
            if existing.customer_id == cmd.customer_id:
                raise DomainError("Khách này đã có trong tờ khai")

        # Block customer who is already an occupant in another active
        # (SUBMITTED / CONFIRMED) declaration — one residence registration
        # per person at a time.
        active_elsewhere = await self.uow.residence_declarations.find_active_by_customer(
            cmd.customer_id
        )
        if active_elsewhere and active_elsewhere.declaration_id != cmd.declaration_id:
            raise DomainError(
                f"Khách này đã có trong tờ khai #{active_elsewhere.declaration_id} "
                f"đang hiệu lực; không thể thêm vào tờ khai khác"
            )

        customer = await self.uow.customers.get(cmd.customer_id)
        if not customer:
            raise NotFoundError("Customer", cmd.customer_id)

        occ = ResidenceOccupant(
            occupant_id=None,
            declaration_id=cmd.declaration_id,
            customer_id=cmd.customer_id,
            relationship_to_host=cmd.relationship_to_host,
            already_registered_elsewhere=cmd.already_registered_elsewhere,
            confirmation_note=cmd.confirmation_note,
        )
        saved = await self.uow.residence_occupants.add(occ)
        await AuditLogger(self.uow).log(
            action="ADD_RESIDENCE_OCCUPANT",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="residence_declaration", target_id=cmd.declaration_id,
            description=f"Thêm khách #{cmd.customer_id} vào tờ khai #{cmd.declaration_id}",
        )
        await self.uow.commit()
        return saved


class MarkOccupantRegisteredHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: MarkOccupantRegisteredCommand) -> ResidenceOccupant:
        occ = await self.uow.residence_occupants.get(cmd.occupant_id)
        if not occ:
            raise NotFoundError("ResidenceOccupant", cmd.occupant_id)

        # Only allow tick "đã đăng ký" after the declaration has been submitted.
        # DRAFT means landlord is still composing — registration confirmation
        # is meaningless until the form has been filed with the authority.
        decl = await self.uow.residence_declarations.get(occ.declaration_id)
        if not decl:
            raise NotFoundError("ResidenceDeclaration", occ.declaration_id)
        if decl.status not in ("SUBMITTED", "CONFIRMED"):
            raise DomainError(
                "Chỉ cập nhật trạng thái đăng ký sau khi tờ khai đã được nộp"
            )

        if cmd.already_registered:
            occ.confirm_registered(cmd.confirmation_note)
        else:
            occ.already_registered_elsewhere = False
            occ.registration_confirmed_at = None
            occ.confirmation_note = cmd.confirmation_note
        saved = await self.uow.residence_occupants.update(occ)
        await AuditLogger(self.uow).log(
            action="MARK_RESIDENCE_OCCUPANT",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="residence_declaration", target_id=occ.declaration_id,
            description=f"Cập nhật trạng thái đăng ký occupant #{cmd.occupant_id}: registered={cmd.already_registered}",
        )
        await self.uow.commit()
        return saved


class FinalizeDeclarationHandler:
    def __init__(self, uow: IUnitOfWork, pdf_service):
        self.uow = uow
        self.pdf_service = pdf_service

    async def handle(self, cmd: FinalizeDeclarationCommand) -> ResidenceDeclaration:
        decl = await self.uow.residence_declarations.get_with_occupants(cmd.declaration_id)
        if not decl:
            raise NotFoundError("ResidenceDeclaration", cmd.declaration_id)
        if not decl.can_finalize(cmd.min_occupants):
            raise DomainError(
                f"Tờ khai phải ở DRAFT và có ít nhất {cmd.min_occupants} người "
                f"(hiện có {len(decl.occupants)}, trạng thái {decl.status})"
            )

        # Generate PDF — pdf_service handles rendering + file write
        pdf_path = await self.pdf_service.generate_ct01(decl)

        decl.finalize(pdf_path, cmd.min_occupants)
        saved = await self.uow.residence_declarations.update(decl)
        await AuditLogger(self.uow).log(
            action="SUBMIT_RESIDENCE_DECLARATION",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="residence_declaration", target_id=saved.declaration_id,
            description=f"Hoàn tất tờ khai cư trú #{saved.declaration_id} ({len(decl.occupants)} người)",
        )
        await self.uow.commit()
        return saved
