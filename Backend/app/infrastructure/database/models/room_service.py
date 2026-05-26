from sqlalchemy import Column, Integer, ForeignKey, Numeric, UniqueConstraint, DateTime, func
from sqlalchemy.orm import relationship
from app.database import Base


class RoomService(Base):
    __tablename__ = "room_services"
    __table_args__ = (UniqueConstraint("room_id", "service_id", name="uq_room_service"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    room_id = Column(Integer, ForeignKey("rooms.room_id", ondelete="CASCADE"), nullable=False)
    service_id = Column(Integer, ForeignKey("services.service_id", ondelete="CASCADE"), nullable=False)
    assigned_price = Column(Numeric(15, 2), nullable=True)
    created_date = Column(DateTime(timezone=True), server_default=func.now())

    room = relationship("Room", back_populates="room_services")
    service = relationship("Service", back_populates="room_services")
