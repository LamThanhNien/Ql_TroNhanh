"""Sign contract command + handler — saves signature image + sends OTP."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.application.services.otp_service import OTPService
from app.domain.entities.contract_signature import ContractSignature
from app.domain.exceptions import DomainError, NotFoundError
from app.infrastructure.notifications.sms_notifier import SMSNotifier


@dataclass
class SignContractCommand:
    contract_id: int
    signer_id: int
    signer_role: int  # 1=Landlord, 2=Tenant
    signature_image: str  # base64 PNG
    signer_ip: str
    signer_user_agent: str
    actor_username: str | None = None


class SignContractHandler:
    def __init__(self, uow: IUnitOfWork, otp_service: OTPService, sms_notifier: SMSNotifier):
        self.uow = uow
        self.otp_service = otp_service
        self.sms_notifier = sms_notifier

    async def handle(self, cmd: SignContractCommand):
        contract = await self.uow.contracts.get(cmd.contract_id)
        if not contract:
            raise NotFoundError("Contract", cmd.contract_id)

        # Validate signing order
        if cmd.signer_role == ContractSignature.ROLE_LANDLORD:
            if not contract.is_signable_by_landlord():
                raise DomainError("Hợp đồng phải ở trạng thái Draft để chủ trọ ký")
        elif cmd.signer_role == ContractSignature.ROLE_TENANT:
            if not contract.is_signable_by_tenant():
                raise DomainError("Chủ trọ phải ký trước khách thuê")
        else:
            raise DomainError("Invalid signer role")

        # Check if already signed by this role
        existing_sig = await self.uow.signatures.find_by_contract_and_role(
            cmd.contract_id, cmd.signer_role
        )
        if existing_sig and existing_sig.is_verified:
            raise DomainError("Đã ký hợp đồng với vai trò này")

        # Remove any previous unverified signature for this role
        if existing_sig and not existing_sig.is_verified:
            await self.uow.signatures.delete(existing_sig.signature_id)

        # Save signature (pending OTP)
        signature = ContractSignature(
            signature_id=None,
            contract_id=cmd.contract_id,
            signer_id=cmd.signer_id,
            signer_role=cmd.signer_role,
            signature_image=cmd.signature_image,
            signer_ip=cmd.signer_ip,
            signer_user_agent=cmd.signer_user_agent,
        )
        await self.uow.signatures.add(signature)

        # Generate OTP
        otp_code = self.otp_service.generate()
        otp_entity = self.otp_service.create_otp_entity(
            account_id=cmd.signer_id,
            contract_id=cmd.contract_id,
            otp_code=otp_code,
        )

        # Invalidate previous OTPs
        await self.uow.otp_verifications.invalidate_all(cmd.signer_id, cmd.contract_id)
        await self.uow.otp_verifications.add(otp_entity)
        await AuditLogger(self.uow).log(
            action="SIGN_CONTRACT",
            actor_id=cmd.signer_id, actor_username=cmd.actor_username, actor_ip=cmd.signer_ip,
            target_type="contract", target_id=cmd.contract_id,
            description=f"Khởi tạo ký hợp đồng #{cmd.contract_id} (vai trò {cmd.signer_role}), gửi OTP",
        )
        await self.uow.commit()

        # Send OTP
        account = await self.uow.accounts.get(cmd.signer_id)
        await self.sms_notifier.send_otp(
            phone=account.phone if account else None,
            email=account.email if account else None,
            otp_code=otp_code,
            message=f"Mã OTP ký hợp đồng #{cmd.contract_id}: {otp_code}. Hết hạn sau 5 phút.",
        )
