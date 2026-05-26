from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, func

from app.database import Base


class LandlordCertificate(Base):
    __tablename__ = "landlord_certificates"

    cert_id = Column(Integer, primary_key=True, autoincrement=True)
    landlord_account_id = Column(
        Integer,
        ForeignKey("accounts.account_id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    cert_path = Column(String(500), nullable=False)
    cert_password_encrypted = Column(Text, nullable=False)
    cert_subject_dn = Column(String(500), nullable=True)
    cert_issuer_dn = Column(String(500), nullable=True)
    cert_serial = Column(String(64), nullable=True)
    cert_valid_from = Column(DateTime(timezone=True), nullable=True)
    cert_valid_to = Column(DateTime(timezone=True), nullable=True)
    uploaded_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
