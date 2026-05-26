from __future__ import annotations
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.onboarding_session import OnboardingSession
from app.domain.repositories.onboarding_session_repository import IOnboardingSessionRepository
from app.infrastructure.database.models.onboarding_session import OnboardingSession as OnboardingSessionModel


def _to_entity(m: OnboardingSessionModel) -> OnboardingSession:
    return OnboardingSession(
        id=m.id,
        landlord_account_id=m.landlord_account_id,
        current_step=m.current_step,
        payload=m.payload or {},
        status=m.status,
        created_at=m.created_at,
        updated_at=m.updated_at,
    )


class OnboardingSessionRepository(IOnboardingSessionRepository):
    def __init__(self, session: AsyncSession):
        self._session = session

    async def add(self, entity: OnboardingSession) -> OnboardingSession:
        m = OnboardingSessionModel(
            landlord_account_id=entity.landlord_account_id,
            current_step=entity.current_step,
            payload=entity.payload,
            status=entity.status,
        )
        self._session.add(m)
        await self._session.flush()
        entity.id = m.id
        return entity

    async def get(self, session_id: int) -> OnboardingSession | None:
        result = await self._session.execute(
            select(OnboardingSessionModel).where(OnboardingSessionModel.id == session_id)
        )
        m = result.scalar_one_or_none()
        return _to_entity(m) if m else None

    async def find_active_for_landlord(self, landlord_account_id: int) -> OnboardingSession | None:
        result = await self._session.execute(
            select(OnboardingSessionModel).where(
                OnboardingSessionModel.landlord_account_id == landlord_account_id,
                OnboardingSessionModel.status == OnboardingSession.STATUS_IN_PROGRESS,
            )
        )
        m = result.scalar_one_or_none()
        return _to_entity(m) if m else None

    async def update(self, entity: OnboardingSession) -> OnboardingSession:
        result = await self._session.execute(
            select(OnboardingSessionModel).where(OnboardingSessionModel.id == entity.id)
        )
        m = result.scalar_one()
        m.current_step = entity.current_step
        m.payload = entity.payload
        m.status = entity.status
        await self._session.flush()
        return entity
