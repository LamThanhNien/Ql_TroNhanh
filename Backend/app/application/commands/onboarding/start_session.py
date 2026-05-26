"""Start onboarding session — returns existing IN_PROGRESS session if landlord has one."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.onboarding_session import OnboardingSession


@dataclass
class StartOnboardingSessionCommand:
    landlord_account_id: int


class StartOnboardingSessionHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: StartOnboardingSessionCommand) -> OnboardingSession:
        existing = await self.uow.onboarding_sessions.find_active_for_landlord(
            cmd.landlord_account_id
        )
        if existing:
            return existing
        session = OnboardingSession.start(landlord_account_id=cmd.landlord_account_id)
        saved = await self.uow.onboarding_sessions.add(session)
        await self.uow.commit()
        return saved
