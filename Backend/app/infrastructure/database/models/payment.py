from sqlalchemy import BigInteger, Column, Integer, Float, String, DateTime, ForeignKey, func
from sqlalchemy.orm import relationship
from app.database import Base


class Payment(Base):
    __tablename__ = "payments"

    payment_id = Column(Integer, primary_key=True, autoincrement=True)
    landlord_account_id = Column(
        Integer,
        ForeignKey("accounts.account_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    bill_id = Column(Integer, ForeignKey("bills.bill_id"), nullable=True)
    customer_id = Column(Integer, ForeignKey("customers.customer_id"), nullable=True)
    amount_paid = Column(Float, nullable=False)
    payment_method = Column(String(50), nullable=True)
    status = Column(Integer, nullable=False, default=0)
    transaction_ref = Column(String(100), nullable=True)
    note = Column(String(255), nullable=True)
    payment_origin = Column(String(20), nullable=True)
    # SePay webhook idempotency key (`id` from webhook payload). UNIQUE at DB
    # layer so a retried/duplicated webhook can never create a second Payment.
    sepay_tx_id = Column(BigInteger, unique=True, nullable=True, index=True)
    created_date = Column(DateTime(timezone=True), server_default=func.now())
    updated_date = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    bill = relationship("Bill", back_populates="payments")
    customer = relationship("Customer", back_populates="payments")
