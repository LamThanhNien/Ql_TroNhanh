"""SQLAlchemy residence declaration + occupant repository implementations."""

from __future__ import annotations

from sqlalchemy import inspect as sa_inspect, select
from sqlalchemy.orm import selectinload

from app.domain.entities.residence_declaration import (
    ResidenceDeclaration as DeclarationEntity,
    ResidenceOccupant as OccupantEntity,
)
from app.domain.repositories.residence_repository import (
    IResidenceDeclarationRepository,
    IResidenceOccupantRepository,
)
from app.infrastructure.database.models.contract import Contract
from app.infrastructure.database.models.residence import ResidenceDeclaration, ResidenceOccupant
from app.infrastructure.database.repositories.base import SqlAlchemyRepository


def _occupant_to_entity(m: ResidenceOccupant) -> OccupantEntity:
    e = object.__new__(OccupantEntity)
    e.occupant_id = m.occupant_id
    e.declaration_id = m.declaration_id
    e.customer_id = m.customer_id
    e.relationship_to_host = m.relationship_to_host
    e.already_registered_elsewhere = bool(m.already_registered_elsewhere)
    e.registration_confirmed_at = m.registration_confirmed_at
    e.confirmation_note = m.confirmation_note
    e.created_date = m.created_date
    e.updated_date = m.updated_date
    return e


class SqlAlchemyResidenceDeclarationRepository(
    SqlAlchemyRepository[DeclarationEntity], IResidenceDeclarationRepository
):
    model_class = ResidenceDeclaration
    pk_field = "declaration_id"

    def _to_entity(self, model: ResidenceDeclaration) -> DeclarationEntity:
        e = object.__new__(DeclarationEntity)
        e.declaration_id = model.declaration_id
        e.room_id = model.room_id
        e.contract_id = model.contract_id
        e.landlord_account_id = model.landlord_account_id
        e.status = model.status
        e.submitted_at = model.submitted_at
        e.expires_at = model.expires_at
        e.ct01_pdf_path = model.ct01_pdf_path
        e.notes = model.notes
        e.target_authority = getattr(model, "target_authority", None)
        e.place_of_filing = getattr(model, "place_of_filing", None)
        e.declaration_date = getattr(model, "declaration_date", None)
        e.created_date = model.created_date
        e.updated_date = model.updated_date
        # Only access .occupants if it was eager-loaded; touching an unloaded
        # collection in an async context raises MissingGreenlet (no async lazy
        # loader is configured).
        unloaded = sa_inspect(model).unloaded if model is not None else set()
        if "occupants" in unloaded:
            e.occupants = []
        else:
            e.occupants = [_occupant_to_entity(o) for o in (model.occupants or [])]
        e.events = []
        return e

    def _to_model(self, entity: DeclarationEntity) -> ResidenceDeclaration:
        return ResidenceDeclaration(
            room_id=entity.room_id,
            contract_id=entity.contract_id,
            landlord_account_id=entity.landlord_account_id,
            status=entity.status,
            submitted_at=entity.submitted_at,
            expires_at=entity.expires_at,
            ct01_pdf_path=entity.ct01_pdf_path,
            notes=entity.notes,
            target_authority=getattr(entity, "target_authority", None),
            place_of_filing=getattr(entity, "place_of_filing", None),
            declaration_date=getattr(entity, "declaration_date", None),
        )

    def _update_model(self, model: ResidenceDeclaration, entity: DeclarationEntity):
        model.room_id = entity.room_id
        model.contract_id = entity.contract_id
        model.landlord_account_id = entity.landlord_account_id
        model.status = entity.status
        model.submitted_at = entity.submitted_at
        model.expires_at = entity.expires_at
        model.ct01_pdf_path = entity.ct01_pdf_path
        model.notes = entity.notes
        if hasattr(model, "target_authority"):
            model.target_authority = getattr(entity, "target_authority", None)
            model.place_of_filing = getattr(entity, "place_of_filing", None)
            model.declaration_date = getattr(entity, "declaration_date", None)

    async def get_with_occupants(self, declaration_id: int) -> DeclarationEntity | None:
        stmt = (
            select(ResidenceDeclaration)
            .options(selectinload(ResidenceDeclaration.occupants))
            .where(ResidenceDeclaration.declaration_id == declaration_id)
        )
        result = await self.session.execute(stmt)
        model = result.scalars().first()
        return self._to_entity(model) if model else None

    async def find_by_room(self, room_id: int) -> list[DeclarationEntity]:
        stmt = (
            select(ResidenceDeclaration)
            .options(selectinload(ResidenceDeclaration.occupants))
            .where(ResidenceDeclaration.room_id == room_id)
            .order_by(ResidenceDeclaration.created_date.desc())
        )
        result = await self.session.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    async def find_by_landlord(self, landlord_account_id: int) -> list[DeclarationEntity]:
        stmt = (
            select(ResidenceDeclaration)
            .options(selectinload(ResidenceDeclaration.occupants))
            .where(ResidenceDeclaration.landlord_account_id == landlord_account_id)
            .order_by(ResidenceDeclaration.created_date.desc())
        )
        result = await self.session.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    async def find_active_by_customer(self, customer_id: int) -> DeclarationEntity | None:
        # Tenant sees latest submitted/confirmed declaration listing them
        stmt = (
            select(ResidenceDeclaration)
            .join(ResidenceOccupant, ResidenceOccupant.declaration_id == ResidenceDeclaration.declaration_id)
            .options(selectinload(ResidenceDeclaration.occupants))
            .where(
                ResidenceOccupant.customer_id == customer_id,
                ResidenceDeclaration.status.in_(["SUBMITTED", "CONFIRMED"]),
            )
            .order_by(ResidenceDeclaration.submitted_at.desc().nullslast())
            .limit(1)
        )
        result = await self.session.execute(stmt)
        model = result.scalars().first()
        return self._to_entity(model) if model else None


class SqlAlchemyResidenceOccupantRepository(
    SqlAlchemyRepository[OccupantEntity], IResidenceOccupantRepository
):
    model_class = ResidenceOccupant
    pk_field = "occupant_id"

    def _to_entity(self, model: ResidenceOccupant) -> OccupantEntity:
        return _occupant_to_entity(model)

    def _to_model(self, entity: OccupantEntity) -> ResidenceOccupant:
        return ResidenceOccupant(
            declaration_id=entity.declaration_id,
            customer_id=entity.customer_id,
            relationship_to_host=entity.relationship_to_host,
            already_registered_elsewhere=entity.already_registered_elsewhere,
            registration_confirmed_at=entity.registration_confirmed_at,
            confirmation_note=entity.confirmation_note,
        )

    def _update_model(self, model: ResidenceOccupant, entity: OccupantEntity):
        model.relationship_to_host = entity.relationship_to_host
        model.already_registered_elsewhere = entity.already_registered_elsewhere
        model.registration_confirmed_at = entity.registration_confirmed_at
        model.confirmation_note = entity.confirmation_note

    async def find_by_declaration(self, declaration_id: int) -> list[OccupantEntity]:
        stmt = (
            select(ResidenceOccupant)
            .where(ResidenceOccupant.declaration_id == declaration_id)
            .order_by(ResidenceOccupant.occupant_id)
        )
        result = await self.session.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]
