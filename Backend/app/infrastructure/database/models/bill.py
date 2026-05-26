from sqlalchemy import Column, Integer, Float, Date, DateTime, ForeignKey, String, Text, UniqueConstraint, func
from sqlalchemy.orm import relationship
from app.database import Base


class Bill(Base):
    __tablename__ = "bills"

    bill_id = Column(Integer, primary_key=True, autoincrement=True)
    landlord_account_id = Column(
        Integer,
        ForeignKey("accounts.account_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    contract_id = Column(Integer, ForeignKey("contracts.contract_id"), nullable=False)
    month = Column(Integer, nullable=False)
    year = Column(Integer, nullable=False)
    total_amount = Column(Float, nullable=False, default=0)
    subtotal_amount = Column(Float, nullable=False, default=0)
    vat_amount = Column(Float, nullable=False, default=0)
    due_date = Column(Date, nullable=True)
    paid = Column(Integer, nullable=False, default=0)  # 0=Unpaid, 1=Paid
    # ── e-invoice signing (TT78/2021 + ND123/2020) ─────────────────────────
    signature_status = Column(Integer, nullable=False, default=0)  # 0=Unsigned 1=Signed 2=Cancelled
    invoice_no = Column(String(20), nullable=True)
    invoice_symbol = Column(String(20), nullable=True)
    xml_content = Column(Text, nullable=True)
    xml_hash = Column(String(64), nullable=True)
    signed_at = Column(DateTime(timezone=True), nullable=True)
    signer_id = Column(Integer, nullable=True)
    signer_cert_serial = Column(String(64), nullable=True)
    version = Column(Integer, nullable=False, default=1)
    import_origin = Column(String(20), nullable=True)
    created_date = Column(DateTime(timezone=True), server_default=func.now())
    updated_date = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    contract = relationship("Contract", back_populates="bills")
    details = relationship("BillDetail", back_populates="bill", cascade="all, delete-orphan")
    payments = relationship("Payment", back_populates="bill")

    __table_args__ = (
        UniqueConstraint(
            "landlord_account_id", "invoice_symbol", "invoice_no",
            name="uq_bills_landlord_invoice_symbol_no",
        ),
    )
