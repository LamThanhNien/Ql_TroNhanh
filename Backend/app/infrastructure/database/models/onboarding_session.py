from sqlalchemy import Column, Integer, String, JSON, DateTime, ForeignKey, func
from app.database import Base


class OnboardingSession(Base):
    __tablename__ = "onboarding_sessions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    landlord_account_id = Column(Integer, ForeignKey("accounts.account_id"), nullable=False, index=True)
    current_step = Column(Integer, nullable=False, default=1)
    payload = Column(JSON, nullable=False)
    status = Column(String(20), nullable=False, default="IN_PROGRESS")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
