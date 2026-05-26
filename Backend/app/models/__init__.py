# Re-export from new infrastructure location for backward compatibility.
# All ORM models now live in app/infrastructure/database/models/.
from app.infrastructure.database.models.account import Account
from app.infrastructure.database.models.customer import Customer
from app.infrastructure.database.models.room import Room
from app.infrastructure.database.models.room_image import RoomImage
from app.infrastructure.database.models.contract import Contract
from app.infrastructure.database.models.bill import Bill
from app.infrastructure.database.models.bill_detail import BillDetail
from app.infrastructure.database.models.service import Service
from app.infrastructure.database.models.payment import Payment
from app.infrastructure.database.models.request import Request
from app.infrastructure.database.models.notification import Notification
from app.infrastructure.database.models.so_dien_nuoc import SoDienNuoc
from app.infrastructure.database.models.config import SystemConfig
from app.infrastructure.database.models.contract_signature import ContractSignatureModel
from app.infrastructure.database.models.otp_verification import OTPVerificationModel
from app.infrastructure.database.models.landlord_profile import LandlordProfile
from app.infrastructure.database.models.activity_log import ActivityLog

__all__ = [
    "Account", "Customer", "Room", "RoomImage", "Contract",
    "Bill", "BillDetail", "Service", "Payment",
    "Request", "Notification", "SoDienNuoc", "SystemConfig",
    "ContractSignatureModel", "OTPVerificationModel",
    "LandlordProfile", "ActivityLog",
]
