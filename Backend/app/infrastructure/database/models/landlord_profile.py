from sqlalchemy import Column, Date, Integer, String, DateTime, ForeignKey, func
from sqlalchemy.orm import relationship
from app.database import Base


class LandlordProfile(Base):
    __tablename__ = "landlord_profiles"

    profile_id = Column(Integer, primary_key=True, autoincrement=True)
    # Each landlord owns exactly one profile.
    landlord_account_id = Column(
        Integer,
        ForeignKey("accounts.account_id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    full_name = Column(String(100), nullable=True)
    cccd = Column(String(20), nullable=True)
    cccd_issue_date = Column(String(20), nullable=True)
    cccd_issue_place = Column(String(100), nullable=True)
    date_of_birth = Column(String(20), nullable=True)
    gender = Column(String(20), nullable=True)
    place_of_origin = Column(String(255), nullable=True)
    address = Column(String(255), nullable=True)
    permanent_address = Column(String(255), nullable=True)
    phone = Column(String(20), nullable=True)
    email = Column(String(100), nullable=True)
    house_address = Column(String(255), nullable=True)
    signature_image = Column(String, nullable=True)
    # ── e-invoice (TT78/2021) ──────────────────────────────────────────────
    tax_code = Column(String(20), nullable=True)
    invoice_symbol = Column(String(20), nullable=True)
    invoice_form = Column(String(10), nullable=True)
    # ── First-time tax declaration tracking ────────────────────────────────
    # Set once the landlord submits their first 01/CNKD declaration to the tax
    # authority. NULL means they have not yet filed; subsequent submissions
    # must reference this date + filing number ("tờ khai tiếp theo").
    first_declaration_date = Column(Date, nullable=True)
    first_declaration_no = Column(String(100), nullable=True)
    updated_date = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    account = relationship("Account", backref="landlord_profile")
