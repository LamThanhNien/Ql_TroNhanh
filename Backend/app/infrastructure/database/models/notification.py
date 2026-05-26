from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, func
from sqlalchemy.orm import relationship
from app.database import Base


class Notification(Base):
    __tablename__ = "notifications"

    notification_id = Column(Integer, primary_key=True, autoincrement=True)
    landlord_account_id = Column(
        Integer,
        ForeignKey("accounts.account_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    sender_id = Column(Integer, ForeignKey("accounts.account_id"), nullable=True)
    receiver_id = Column(Integer, ForeignKey("accounts.account_id"), nullable=False)
    title = Column(String(200), nullable=False)
    content = Column(String(2000), nullable=False)
    type = Column(Integer, nullable=False, default=0)
    reference_id = Column(Integer, nullable=True)
    is_read = Column(Boolean, nullable=False, default=False)
    created_date = Column(DateTime(timezone=True), server_default=func.now())

    sender = relationship("Account", back_populates="sent_notifications", foreign_keys=[sender_id])
    receiver = relationship("Account", back_populates="received_notifications", foreign_keys=[receiver_id])
