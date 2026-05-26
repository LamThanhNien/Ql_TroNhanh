"""SQLAlchemy implementation of ILandlordCertificateRepository."""

from __future__ import annotations

from sqlalchemy import select, delete

from app.domain.entities.landlord_certificate import LandlordCertificate as CertEntity
from app.domain.repositories.landlord_certificate_repository import ILandlordCertificateRepository
from app.infrastructure.database.models.landlord_certificate import LandlordCertificate


class SqlAlchemyLandlordCertificateRepository(ILandlordCertificateRepository):
    def __init__(self, session):
        self.session = session

    async def get_for_account(self, account_id: int) -> CertEntity | None:
        stmt = select(LandlordCertificate).where(
            LandlordCertificate.landlord_account_id == account_id
        )
        m = (await self.session.execute(stmt)).scalar_one_or_none()
        return self._to_entity(m) if m else None

    async def upsert(self, cert: CertEntity) -> CertEntity:
        existing = await self.session.execute(
            select(LandlordCertificate).where(
                LandlordCertificate.landlord_account_id == cert.landlord_account_id
            )
        )
        m = existing.scalar_one_or_none()
        if m is None:
            m = LandlordCertificate(
                landlord_account_id=cert.landlord_account_id,
                cert_path=cert.cert_path,
                cert_password_encrypted=cert.cert_password_encrypted,
                cert_subject_dn=cert.cert_subject_dn,
                cert_issuer_dn=cert.cert_issuer_dn,
                cert_serial=cert.cert_serial,
                cert_valid_from=cert.cert_valid_from,
                cert_valid_to=cert.cert_valid_to,
            )
            self.session.add(m)
        else:
            m.cert_path = cert.cert_path
            m.cert_password_encrypted = cert.cert_password_encrypted
            m.cert_subject_dn = cert.cert_subject_dn
            m.cert_issuer_dn = cert.cert_issuer_dn
            m.cert_serial = cert.cert_serial
            m.cert_valid_from = cert.cert_valid_from
            m.cert_valid_to = cert.cert_valid_to
        await self.session.flush()
        await self.session.refresh(m)
        return self._to_entity(m)

    async def delete(self, account_id: int) -> bool:
        result = await self.session.execute(
            delete(LandlordCertificate).where(
                LandlordCertificate.landlord_account_id == account_id
            )
        )
        return (result.rowcount or 0) > 0

    @staticmethod
    def _to_entity(m: LandlordCertificate) -> CertEntity:
        return CertEntity(
            cert_id=m.cert_id,
            landlord_account_id=m.landlord_account_id,
            cert_path=m.cert_path,
            cert_password_encrypted=m.cert_password_encrypted,
            cert_subject_dn=m.cert_subject_dn,
            cert_issuer_dn=m.cert_issuer_dn,
            cert_serial=m.cert_serial,
            cert_valid_from=m.cert_valid_from,
            cert_valid_to=m.cert_valid_to,
            uploaded_at=m.uploaded_at,
        )
