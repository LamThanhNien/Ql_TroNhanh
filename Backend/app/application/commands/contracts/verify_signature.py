"""Verify signature OTP command + handler."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.application.services.otp_service import OTPService
from app.domain.entities.contract import Contract
from app.domain.entities.contract_signature import ContractSignature
from app.domain.exceptions import DomainError, NotFoundError


@dataclass
class VerifySignatureCommand:
    contract_id: int
    signer_id: int
    otp_code: str
    actor_username: str | None = None
    actor_ip: str | None = None


class VerifySignatureHandler:
    def __init__(self, uow: IUnitOfWork, otp_service: OTPService):
        self.uow = uow
        self.otp_service = otp_service

    async def handle(self, cmd: VerifySignatureCommand) -> Contract:
        # Find pending OTP
        otp_record = await self.uow.otp_verifications.find_pending(
            account_id=cmd.signer_id,
            contract_id=cmd.contract_id,
        )
        if not otp_record:
            raise DomainError("Không tìm thấy mã OTP. Vui lòng ký lại.")

        if otp_record.is_expired():
            raise DomainError("Mã OTP đã hết hạn. Vui lòng gửi lại.")

        if not self.otp_service.verify_otp(cmd.otp_code, otp_record.otp_hash):
            raise DomainError("Mã OTP không đúng")

        # Mark OTP used
        otp_record.mark_used()
        await self.uow.otp_verifications.update(otp_record)

        # Update signature with verification
        signature = await self.uow.signatures.find_pending(
            contract_id=cmd.contract_id,
            signer_id=cmd.signer_id,
        )
        if not signature:
            raise DomainError("Không tìm thấy chữ ký chờ xác thực")

        signature.otp_verified_at = datetime.now(timezone.utc)
        signature.otp_hash = otp_record.otp_hash
        await self.uow.signatures.update(signature)

        # Update contract status
        contract = await self.uow.contracts.get(cmd.contract_id)
        if not contract:
            raise NotFoundError("Contract", cmd.contract_id)

        if signature.signer_role == ContractSignature.ROLE_LANDLORD:
            contract.landlord_sign()
            # Stamp the moment of verified landlord signature so the cron job
            # can auto-cancel contracts the tenant never countersigns in time.
            contract.landlord_signed_at = datetime.now(timezone.utc)
        elif signature.signer_role == ContractSignature.ROLE_TENANT:
            contract.tenant_sign()
            # Contract is now fully signed → room becomes rented
            room = await self.uow.rooms.get(contract.room_id)
            if room and room.is_available():
                room.mark_rented()
                await self.uow.rooms.update(room)

        await self.uow.contracts.update(contract)
        await AuditLogger(self.uow).log(
            action="VERIFY_SIGNATURE",
            actor_id=cmd.signer_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="contract", target_id=contract.contract_id,
            description=f"Xác thực OTP ký hợp đồng #{contract.contract_id} (vai trò {signature.signer_role})",
        )
        await self.uow.commit()
        return contract
