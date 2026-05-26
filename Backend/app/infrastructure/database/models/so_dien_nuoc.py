from sqlalchemy import Column, Integer, Float, DateTime, ForeignKey, String, func
from sqlalchemy.orm import relationship
from app.database import Base


class SoDienNuoc(Base):
    __tablename__ = "so_dien_nuoc"

    id = Column(Integer, primary_key=True, autoincrement=True)
    landlord_account_id = Column(
        Integer,
        ForeignKey("accounts.account_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    room_id = Column(Integer, ForeignKey("rooms.room_id"), nullable=False)
    month = Column(Integer, nullable=False)
    year = Column(Integer, nullable=False)
    electric_start = Column(Float, nullable=False, default=0)
    electric_end = Column(Float, nullable=False, default=0)
    water_start = Column(Float, nullable=False, default=0)
    water_end = Column(Float, nullable=False, default=0)
    source = Column(String(20), nullable=False, default="MANUAL")
    confirmation_status = Column(String(30), nullable=False, default="CONFIRMED")
    confirmed_at = Column(DateTime(timezone=True), nullable=True)
    created_date = Column(DateTime(timezone=True), server_default=func.now())
    updated_date = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    room = relationship("Room", back_populates="so_dien_nuocs")

    @property
    def electric_usage(self) -> float:
        return self.electric_end - self.electric_start

    @property
    def water_usage(self) -> float:
        return self.water_end - self.water_start
