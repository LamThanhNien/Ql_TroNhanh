"""SQLAlchemy Unit of Work — wraps AsyncSession, instantiates all repositories."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.application.unit_of_work import IUnitOfWork
from app.infrastructure.database.repositories.account_repository import SqlAlchemyAccountRepository
from app.infrastructure.database.repositories.bill_repository import SqlAlchemyBillRepository
from app.infrastructure.database.repositories.config_repository import SqlAlchemyConfigRepository
from app.infrastructure.database.repositories.contract_repository import SqlAlchemyContractRepository
from app.infrastructure.database.repositories.customer_repository import SqlAlchemyCustomerRepository
from app.infrastructure.database.repositories.notification_repository import SqlAlchemyNotificationRepository
from app.infrastructure.database.repositories.otp_repository import SqlAlchemyOTPRepository
from app.infrastructure.database.repositories.payment_repository import SqlAlchemyPaymentRepository
from app.infrastructure.database.repositories.request_repository import SqlAlchemyRequestRepository
from app.infrastructure.database.repositories.room_repository import SqlAlchemyRoomRepository
from app.infrastructure.database.repositories.service_repository import SqlAlchemyServiceRepository
from app.infrastructure.database.repositories.signature_repository import SqlAlchemySignatureRepository
from app.infrastructure.database.repositories.iot_device_map_repository import SqlAlchemyIotDeviceMapRepository
from app.infrastructure.database.repositories.residence_repository import (
    SqlAlchemyResidenceDeclarationRepository,
    SqlAlchemyResidenceOccupantRepository,
)
from app.infrastructure.database.repositories.utility_reading_repository import SqlAlchemyUtilityReadingRepository
from app.infrastructure.database.repositories.landlord_profile_repository import SqlAlchemyLandlordProfileRepository
from app.infrastructure.database.repositories.landlord_certificate_repository import SqlAlchemyLandlordCertificateRepository
from app.infrastructure.database.repositories.activity_log_repository import SqlAlchemyActivityLogRepository
from app.infrastructure.database.repositories.room_image_repository import SqlAlchemyRoomImageRepository
from app.infrastructure.database.repositories.onboarding_session_repository import OnboardingSessionRepository


class SqlAlchemyUnitOfWork(IUnitOfWork):
    def __init__(self, session: AsyncSession):
        self._session = session
        self.accounts = SqlAlchemyAccountRepository(session)
        self.rooms = SqlAlchemyRoomRepository(session)
        self.room_images = SqlAlchemyRoomImageRepository(session)
        self.customers = SqlAlchemyCustomerRepository(session)
        self.contracts = SqlAlchemyContractRepository(session)
        self.bills = SqlAlchemyBillRepository(session)
        self.payments = SqlAlchemyPaymentRepository(session)
        self.services = SqlAlchemyServiceRepository(session)
        self.utility_readings = SqlAlchemyUtilityReadingRepository(session)
        self.requests = SqlAlchemyRequestRepository(session)
        self.notifications = SqlAlchemyNotificationRepository(session)
        self.config = SqlAlchemyConfigRepository(session)
        self.signatures = SqlAlchemySignatureRepository(session)
        self.otp_verifications = SqlAlchemyOTPRepository(session)
        self.iot_device_maps = SqlAlchemyIotDeviceMapRepository(session)
        self.residence_declarations = SqlAlchemyResidenceDeclarationRepository(session)
        self.residence_occupants = SqlAlchemyResidenceOccupantRepository(session)
        self.landlord_profile = SqlAlchemyLandlordProfileRepository(session)
        self.landlord_certificates = SqlAlchemyLandlordCertificateRepository(session)
        self.activity_logs = SqlAlchemyActivityLogRepository(session)
        self.onboarding_sessions = OnboardingSessionRepository(session)

    async def commit(self) -> None:
        await self._session.commit()

    async def rollback(self) -> None:
        await self._session.rollback()

    async def __aenter__(self) -> SqlAlchemyUnitOfWork:
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        if exc_type:
            await self.rollback()
