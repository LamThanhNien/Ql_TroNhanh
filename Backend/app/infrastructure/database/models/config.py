from sqlalchemy import BigInteger, Column, Float, ForeignKey, Integer, String, DateTime, func
from app.database import Base


class SystemConfig(Base):
    __tablename__ = "system_config"

    config_id = Column(Integer, primary_key=True, autoincrement=True)
    # Tenant scope — each landlord has exactly one config record.
    # Admin (role=0) has a global record with landlord_account_id = NULL.
    landlord_account_id = Column(
        Integer,
        ForeignKey("accounts.account_id", ondelete="CASCADE"),
        nullable=True,
        unique=True,
        index=True,
    )
    # Branding
    website_name = Column(String(200), nullable=True, default="Quản Lý Nhà Trọ")
    logo_url = Column(String(500), nullable=True)
    contact_phone = Column(String(20), nullable=True)
    contact_email = Column(String(100), nullable=True)
    address = Column(String(255), nullable=True)
    # Payment gateway
    payment_api_key = Column(String(255), nullable=True)
    payment_secret_key = Column(String(255), nullable=True)
    payment_return_url = Column(String(500), nullable=True)
    momo_partner_code = Column(String(100), nullable=True)
    # VietQR bank transfer
    bank_short_code = Column(String(20), nullable=True)        # e.g. VCB, TCB, OCB
    bank_account_number = Column(String(50), nullable=True)
    bank_account_name = Column(String(200), nullable=True)
    sepay_webhook_token = Column(String(255), nullable=True)   # token to validate SePay callback
    # Pricing
    electric_price = Column(Integer, nullable=True, default=3500)
    water_price = Column(Integer, nullable=True, default=15000)
    # VN 2026 tax (Luật GTGT 48/2024 + Luật TNCN 2025, hiệu lực 01/01/2026)
    tax_threshold_vnd = Column(BigInteger, nullable=False, default=500_000_000)
    tax_vat_rate = Column(Float, nullable=False, default=0.05)
    tax_pit_rate = Column(Float, nullable=False, default=0.02)
    # "EXCESS" or "FULL" — see TaxReportService docstring for legal context.
    tax_pit_basis = Column(String(20), nullable=False, default="EXCESS")
    tax_business_code = Column(String(10), nullable=False, default="55203")
    meter_mode = Column(String(10), nullable=False, default="MANUAL")
    tax_authority_name = Column(String(255), nullable=True)
    tax_authority_code = Column(String(50), nullable=True)
    tax_declaration_kind = Column(String(20), nullable=False, default="FIRST")
    tax_declaration_supplement_no = Column(Integer, nullable=True)
    tax_business_address = Column(String(500), nullable=True)
    tax_business_district = Column(String(100), nullable=True)
    tax_business_province = Column(String(100), nullable=True)
    tax_law_reference = Column(String(255), nullable=True,
                               default="TT18/2026/TT-BTC + TT40/2021/TT-BTC")

    updated_date = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
