from __future__ import annotations

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.landlord_profile import LandlordProfile


class GetLandlordProfileHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self) -> LandlordProfile | None:
        return await self.uow.landlord_profile.get_singleton()
