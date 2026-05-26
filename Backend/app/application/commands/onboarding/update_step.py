"""Update onboarding step — advance the wizard one step at a time."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.onboarding_session import OnboardingSession
from app.domain.exceptions import DomainError, NotFoundError


@dataclass
class UpdateOnboardingStepCommand:
    session_id: int
    landlord_account_id: int
    next_step: int
    payload_patch: dict


class UpdateOnboardingStepHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: UpdateOnboardingStepCommand) -> OnboardingSession:
        session = await self.uow.onboarding_sessions.get(cmd.session_id)
        if not session:
            raise NotFoundError("OnboardingSession", cmd.session_id)
        if session.landlord_account_id != cmd.landlord_account_id:
            raise DomainError("Session does not belong to this landlord")
        session.advance_to(cmd.next_step, payload_patch=cmd.payload_patch)
        updated = await self.uow.onboarding_sessions.update(session)
        await self.uow.commit()
        return updated
