from sqlalchemy import Column, Integer, Float, Date, String, DateTime, ForeignKey, func
from sqlalchemy.orm import relationship
from app.database import Base


class Contract(Base):
    __tablename__ = "contracts"

    contract_id = Column(Integer, primary_key=True, autoincrement=True)
    landlord_account_id = Column(
        Integer,
        ForeignKey("accounts.account_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    customer_id = Column(Integer, ForeignKey("customers.customer_id"), nullable=False)
    room_id = Column(Integer, ForeignKey("rooms.room_id"), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    deposit = Column(Float, nullable=False, default=0)
    status = Column(Integer, nullable=False, default=0)  # 0=Draft, 1=LandlordSigned, 2=Active, 3=Ended, 4=Cancelled
    note = Column(String(500), nullable=True)
    tax_mode = Column(String(30), nullable=False, default="LANDLORD_BEARS")
    content_hash = Column(String(64), nullable=True)
    version = Column(Integer, nullable=False, default=1, server_default="1")
    # Grace period (in months) after end_date during which the contract is
    # still considered active to allow the tenant to settle outstanding debt
    # before the room is released. Effective expire = end_date + max_debt_months.
    max_debt_months = Column(Integer, nullable=False, default=0, server_default="0")
    # When the landlord OTP-verified their signature. Used by the cron job to
    # auto-cancel contracts that the tenant never countersigns within 1 day.
    landlord_signed_at = Column(DateTime(timezone=True), nullable=True)
    import_mode = Column(String(20), nullable=True)
    legacy_paper_url = Column(String(500), nullable=True)
    imported_at = Column(DateTime(timezone=True), nullable=True)
    created_date = Column(DateTime(timezone=True), server_default=func.now())
    updated_date = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    customer = relationship("Customer", back_populates="contracts")
    room = relationship("Room", back_populates="contracts")
    bills = relationship("Bill", back_populates="contract")
