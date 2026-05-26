from __future__ import annotations
from abc import ABC, abstractmethod
from app.domain.entities.onboarding_session import OnboardingSession


class IOnboardingSessionRepository(ABC):
    @abstractmethod
    async def add(self, session: OnboardingSession) -> OnboardingSession: ...

    @abstractmethod
    async def get(self, session_id: int) -> OnboardingSession | None: ...

    @abstractmethod
    async def find_active_for_landlord(self, landlord_account_id: int) -> OnboardingSession | None: ...

    @abstractmethod
    async def update(self, session: OnboardingSession) -> OnboardingSession: ...
