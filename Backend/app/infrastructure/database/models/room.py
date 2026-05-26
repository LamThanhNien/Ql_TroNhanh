from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import relationship
from app.database import Base


class Room(Base):
    __tablename__ = "rooms"
    __table_args__ = (
        UniqueConstraint(
            "landlord_account_id",
            "room_number",
            name="uq_rooms_landlord_room_number",
        ),
    )

    room_id = Column(Integer, primary_key=True, autoincrement=True)
    landlord_account_id = Column(
        Integer,
        ForeignKey("accounts.account_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    room_number = Column(String(20), nullable=False, index=True)
    price = Column(Float, nullable=False)
    area = Column(Float, nullable=True)
    address = Column(String(255), nullable=True)
    description = Column(String(500), nullable=True)
    status = Column(Integer, nullable=False, default=0)  # 0=Empty, 1=Rented, 2=Maintenance
    import_source = Column(String(20), nullable=True)
    created_date = Column(DateTime(timezone=True), server_default=func.now())
    updated_date = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    room_services = relationship("RoomService", back_populates="room", cascade="all, delete-orphan")
    contracts = relationship("Contract", back_populates="room")
    so_dien_nuocs = relationship("SoDienNuoc", back_populates="room")
    requests = relationship("Request", back_populates="room")
    images = relationship(
        "RoomImage",
        back_populates="room",
        cascade="all, delete-orphan",
        order_by="RoomImage.created_date.asc()",
    )
