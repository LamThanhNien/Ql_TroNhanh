"""Resend OTP command + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork
from app.application.services.otp_service import OTPService
from app.domain.exceptions import NotFoundError
from app.infrastructure.notifications.sms_notifier import SMSNotifier


@dataclass
class ResendOTPCommand:
    contract_id: int
    signer_id: int


class ResendOTPHandler:
    def __init__(self, uow: IUnitOfWork, otp_service: OTPService, sms_notifier: SMSNotifier):
        self.uow = uow
        self.otp_service = otp_service
        self.sms_notifier = sms_notifier

    async def handle(self, cmd: ResendOTPCommand):
        # Invalidate existing OTPs
        await self.uow.otp_verifications.invalidate_all(cmd.signer_id, cmd.contract_id)

        # Generate new OTP
        otp_code = self.otp_service.generate()
        otp_entity = self.otp_service.create_otp_entity(
            account_id=cmd.signer_id,
            contract_id=cmd.contract_id,
            otp_code=otp_code,
        )
        await self.uow.otp_verifications.add(otp_entity)
        await self.uow.commit()

        # Send
        account = await self.uow.accounts.get(cmd.signer_id)
        if not account:
            raise NotFoundError("Account", cmd.signer_id)

        await self.sms_notifier.send_otp(
            phone=account.phone,
            email=account.email,
            otp_code=otp_code,
            message=f"Mã OTP mới ký hợp đồng #{cmd.contract_id}: {otp_code}. Hết hạn sau 5 phút.",
        )
