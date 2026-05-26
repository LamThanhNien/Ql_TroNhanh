from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import relationship
from app.database import Base


class Customer(Base):
    __tablename__ = "customers"
    __table_args__ = (
        UniqueConstraint("landlord_account_id", "cccd", name="uq_customers_landlord_cccd"),
        UniqueConstraint("landlord_account_id", "phone", name="uq_customers_landlord_phone"),
    )

    customer_id = Column(Integer, primary_key=True, autoincrement=True)
    landlord_account_id = Column(
        Integer,
        ForeignKey("accounts.account_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    full_name = Column(String(100), nullable=False)
    phone = Column(String(20), nullable=True)
    email = Column(String(100), nullable=True)
    cccd = Column(String(20), nullable=True)
    date_of_birth = Column(String(20), nullable=True)
    gender = Column(String(20), nullable=True)
    place_of_origin = Column(String(255), nullable=True)
    address = Column(String(255), nullable=True)
    permanent_address = Column(String(255), nullable=True)
    account_id = Column(Integer, ForeignKey("accounts.account_id"), nullable=True, unique=True)
    created_date = Column(DateTime(timezone=True), server_default=func.now())
    updated_date = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    account = relationship("Account", back_populates="customer", foreign_keys=[account_id])
    contracts = relationship("Contract", back_populates="customer")
    requests = relationship("Request", back_populates="customer")
    payments = relationship("Payment", back_populates="customer")
