"""Upload PKCS#12 certificate command + handler."""

from __future__ import annotations

import os
from dataclasses import dataclass

from app.application.services.audit_logger import AuditLogger
from app.application.services.cert_password_crypto import encrypt_password
from app.application.services.invoice_signer import load_pkcs12
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.landlord_certificate import LandlordCertificate
from app.domain.exceptions import DomainError


CERT_DIR = os.path.join("private_uploads", "certs")


@dataclass
class UploadCertificateCommand:
    account_id: int
    p12_bytes: bytes
    password: str
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class UploadCertificateHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: UploadCertificateCommand) -> LandlordCertificate:
        # Parse P12 (validates password + extracts metadata)
        try:
            bundle = load_pkcs12(cmd.p12_bytes, cmd.password)
        except Exception as exc:
            raise DomainError(f"File P12 không hợp lệ hoặc sai mật khẩu: {exc}")

        # Persist P12 file
        os.makedirs(CERT_DIR, exist_ok=True)
        filename = f"landlord_{cmd.account_id}.p12"
        cert_path = os.path.join(CERT_DIR, filename)
        with open(cert_path, "wb") as fh:
            fh.write(cmd.p12_bytes)

        # Encrypt password
        encrypted_pw = encrypt_password(cmd.password)

        cert = LandlordCertificate(
            cert_id=None,
            landlord_account_id=cmd.account_id,
            cert_path=cert_path,
            cert_password_encrypted=encrypted_pw,
            cert_subject_dn=bundle.subject_dn,
            cert_issuer_dn=bundle.issuer_dn,
            cert_serial=bundle.serial,
            cert_valid_from=bundle.valid_from,
            cert_valid_to=bundle.valid_to,
        )
        saved = await self.uow.landlord_certificates.upsert(cert)

        await AuditLogger(self.uow).log(
            action="UPLOAD_CERT",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="landlord_certificate", target_id=saved.cert_id,
            description=f"Tải lên CA cert serial={bundle.serial} (hết hạn {bundle.valid_to})",
        )
        await self.uow.commit()
        return saved
