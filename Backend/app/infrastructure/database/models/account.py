from sqlalchemy import Column, Integer, String, DateTime, func
from sqlalchemy.orm import relationship
from app.database import Base


class Account(Base):
    __tablename__ = "accounts"

    account_id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    password = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=False)
    phone = Column(String(20), nullable=True)
    email = Column(String(100), nullable=True)
    cccd = Column(String(20), nullable=True, unique=True)
    role = Column(Integer, nullable=False, default=2)  # 0=Admin, 1=Landlord, 2=Tenant
    status = Column(Integer, nullable=False, default=1)  # 0=Locked, 1=Active
    must_change_password = Column(Integer, nullable=False, default=1, server_default='1')  # 1=must change, 0=ok
    iot_enabled = Column(Integer, nullable=False, default=0, server_default='0')
    created_date = Column(DateTime(timezone=True), server_default=func.now())
    updated_date = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    customer = relationship(
        "Customer",
        back_populates="account",
        uselist=False,
        foreign_keys="Customer.account_id",
    )
    sent_notifications = relationship("Notification", back_populates="sender", foreign_keys="Notification.sender_id")
    received_notifications = relationship("Notification", back_populates="receiver", foreign_keys="Notification.receiver_id")
