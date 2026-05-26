from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, UniqueConstraint, func
from app.database import Base


class ContractSignatureModel(Base):
    __tablename__ = "contract_signatures"

    signature_id = Column(Integer, primary_key=True, autoincrement=True)
    contract_id = Column(Integer, ForeignKey("contracts.contract_id"), nullable=False)
    signer_id = Column(Integer, ForeignKey("accounts.account_id"), nullable=False)
    signer_role = Column(Integer, nullable=False)  # 1=Landlord, 2=Tenant
    signature_image = Column(String, nullable=False)  # base64 PNG
    otp_hash = Column(String(255), nullable=True)
    otp_verified_at = Column(DateTime(timezone=True), nullable=True)
    signer_ip = Column(String(45), nullable=True)
    signer_user_agent = Column(String(500), nullable=True)
    signed_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("contract_id", "signer_role", name="uq_contract_signer_role"),
    )
