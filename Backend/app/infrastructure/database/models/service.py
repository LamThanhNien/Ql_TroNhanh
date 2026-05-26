from sqlalchemy import Column, Integer, Float, String, DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import relationship
from app.database import Base


class Service(Base):
    __tablename__ = "services"
    __table_args__ = (
        UniqueConstraint(
            "landlord_account_id", "service_name",
            name="uq_services_landlord_name",
        ),
    )

    service_id = Column(Integer, primary_key=True, autoincrement=True)
    landlord_account_id = Column(
        Integer,
        ForeignKey("accounts.account_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    service_name = Column(String(100), nullable=False)
    unit_price = Column(Float, nullable=False)
    unit = Column(String(50), nullable=True)
    description = Column(String(255), nullable=True)
    created_date = Column(DateTime(timezone=True), server_default=func.now())
    updated_date = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    room_services = relationship("RoomService", back_populates="service")
