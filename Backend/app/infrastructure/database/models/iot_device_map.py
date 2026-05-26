"""ORM model for iot_device_room_map table."""

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database import Base


class IotDeviceMapModel(Base):
    __tablename__ = "iot_device_room_map"

    id = Column(Integer, primary_key=True, autoincrement=True)
    landlord_account_id = Column(
        Integer,
        ForeignKey("accounts.account_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    device_id = Column(String(64), unique=True, nullable=False, index=True)
    room_id = Column(Integer, ForeignKey("rooms.room_id"), nullable=False)
    label = Column(String(100), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    service_enabled = Column(Boolean, default=True, nullable=False, server_default="true")
    created_date = Column(DateTime(timezone=True), server_default=func.now())
    updated_date = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    room = relationship("Room", backref="iot_devices")
