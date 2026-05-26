"""Delete landlord certificate command + handler."""

from __future__ import annotations

import os
from dataclasses import dataclass

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.exceptions import NotFoundError


@dataclass
class DeleteCertificateCommand:
    account_id: int
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class DeleteCertificateHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: DeleteCertificateCommand) -> None:
        cert = await self.uow.landlord_certificates.get_for_account(cmd.account_id)
        if not cert:
            raise NotFoundError("LandlordCertificate", cmd.account_id)

        # Delete file (best-effort — DB row removal is the source of truth)
        try:
            if cert.cert_path and os.path.exists(cert.cert_path):
                os.remove(cert.cert_path)
        except OSError:
            pass

        await self.uow.landlord_certificates.delete(cmd.account_id)
        await AuditLogger(self.uow).log(
            action="DELETE_CERT",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="landlord_certificate", target_id=cert.cert_id,
            description=f"Xóa CA cert serial={cert.cert_serial}",
        )
        await self.uow.commit()
