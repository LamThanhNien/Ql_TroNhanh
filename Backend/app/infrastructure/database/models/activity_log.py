from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, func
from app.database import Base


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    log_id = Column(Integer, primary_key=True, autoincrement=True)
    # Tenant scope: which landlord's data this log relates to.
    # Nullable for global events (login, admin actions outside any landlord).
    landlord_account_id = Column(
        Integer,
        ForeignKey("accounts.account_id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    account_id = Column(Integer, nullable=True)             # actor (raw)
    username = Column(String(50), nullable=True)
    actor_role = Column(Integer, nullable=True)             # denormalized for fast query
    impersonated_landlord_id = Column(
        Integer,
        ForeignKey("accounts.account_id", ondelete="SET NULL"),
        nullable=True,
    )
    action = Column(String(100), nullable=False)
    target_type = Column(String(50), nullable=True)
    target_id = Column(Integer, nullable=True)
    description = Column(String(500), nullable=True)
    ip_address = Column(String(50), nullable=True)
    created_date = Column(DateTime(timezone=True), server_default=func.now())
