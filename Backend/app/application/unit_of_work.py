"""Unit of Work interface — transaction boundary for all repositories."""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.domain.repositories.account_repository import IAccountRepository
from app.domain.repositories.bill_repository import IBillRepository
from app.domain.repositories.config_repository import IConfigRepository
from app.domain.repositories.contract_repository import IContractRepository
from app.domain.repositories.customer_repository import ICustomerRepository
from app.domain.repositories.notification_repository import INotificationRepository
from app.domain.repositories.otp_repository import IOTPRepository
from app.domain.repositories.payment_repository import IPaymentRepository
from app.domain.repositories.request_repository import IRequestRepository
from app.domain.repositories.room_repository import IRoomRepository
from app.domain.repositories.service_repository import IServiceRepository
from app.domain.repositories.signature_repository import ISignatureRepository
from app.domain.repositories.iot_device_map_repository import IIotDeviceMapRepository
from app.domain.repositories.residence_repository import (
    IResidenceDeclarationRepository,
    IResidenceOccupantRepository,
)
from app.domain.repositories.utility_reading_repository import IUtilityReadingRepository
from app.domain.repositories.landlord_profile_repository import ILandlordProfileRepository
from app.domain.repositories.landlord_certificate_repository import ILandlordCertificateRepository
from app.domain.repositories.activity_log_repository import IActivityLogRepository
from app.domain.repositories.room_image_repository import IRoomImageRepository
from app.domain.repositories.onboarding_session_repository import IOnboardingSessionRepository


class IUnitOfWork(ABC):
    accounts: IAccountRepository
    rooms: IRoomRepository
    room_images: IRoomImageRepository
    customers: ICustomerRepository
    contracts: IContractRepository
    bills: IBillRepository
    payments: IPaymentRepository
    services: IServiceRepository
    utility_readings: IUtilityReadingRepository
    requests: IRequestRepository
    notifications: INotificationRepository
    config: IConfigRepository
    signatures: ISignatureRepository
    otp_verifications: IOTPRepository
    iot_device_maps: IIotDeviceMapRepository
    residence_declarations: IResidenceDeclarationRepository
    residence_occupants: IResidenceOccupantRepository
    landlord_profile: ILandlordProfileRepository
    landlord_certificates: ILandlordCertificateRepository
    activity_logs: IActivityLogRepository
    onboarding_sessions: IOnboardingSessionRepository

    @abstractmethod
    async def commit(self) -> None: ...

    @abstractmethod
    async def rollback(self) -> None: ...

    async def __aenter__(self) -> IUnitOfWork:
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        if exc_type:
            await self.rollback()
