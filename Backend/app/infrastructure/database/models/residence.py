"""SQLAlchemy models — residence declaration (CT01) + occupants."""

from sqlalchemy import Boolean, Column, Date, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import relationship

from app.database import Base


class ResidenceDeclaration(Base):
    __tablename__ = "residence_declarations"

    declaration_id = Column(Integer, primary_key=True, autoincrement=True)
    room_id = Column(Integer, ForeignKey("rooms.room_id"), nullable=False, index=True)
    contract_id = Column(Integer, ForeignKey("contracts.contract_id"), nullable=True)
    landlord_account_id = Column(Integer, ForeignKey("accounts.account_id"), nullable=False)
    status = Column(String(20), nullable=False, default="DRAFT")
    submitted_at = Column(DateTime(timezone=True), nullable=True)
    expires_at = Column(Date, nullable=True)
    ct01_pdf_path = Column(String(512), nullable=True)
    notes = Column(Text, nullable=True)
    # ── CT01 form metadata (TT 66/2023/TT-BCA) ─────────────────────────────
    # Cơ quan công an nhận tờ khai (mục "Kính gửi"). VD: "Công an phường X".
    target_authority = Column(String(255), nullable=True)
    # Địa danh nơi kê khai (in dưới dòng cuối). VD: "Hà Nội".
    place_of_filing = Column(String(100), nullable=True)
    # Ngày kê khai gốc — để in lại đúng ngày, không lấy date.today() lúc download.
    declaration_date = Column(Date, nullable=True)
    created_date = Column(DateTime(timezone=True), server_default=func.now())
    updated_date = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    occupants = relationship(
        "ResidenceOccupant",
        back_populates="declaration",
        cascade="all, delete-orphan",
    )


class ResidenceOccupant(Base):
    __tablename__ = "residence_occupants"

    occupant_id = Column(Integer, primary_key=True, autoincrement=True)
    declaration_id = Column(
        Integer,
        ForeignKey("residence_declarations.declaration_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    customer_id = Column(Integer, ForeignKey("customers.customer_id"), nullable=False)
    relationship_to_host = Column(String(30), nullable=False, default="THUÊ")
    already_registered_elsewhere = Column(Boolean, nullable=False, default=False)
    registration_confirmed_at = Column(DateTime(timezone=True), nullable=True)
    confirmation_note = Column(Text, nullable=True)
    created_date = Column(DateTime(timezone=True), server_default=func.now())
    updated_date = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    declaration = relationship("ResidenceDeclaration", back_populates="occupants")
