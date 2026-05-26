from sqlalchemy import Column, Integer, Float, String, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base


class BillDetail(Base):
    __tablename__ = "bill_details"

    detail_id = Column(Integer, primary_key=True, autoincrement=True)
    bill_id = Column(Integer, ForeignKey("bills.bill_id"), nullable=False)
    type = Column(String(20), nullable=False)  # ROOM, SERVICE, ELECTRIC, WATER
    description = Column(String(255), nullable=True)
    quantity = Column(Float, nullable=False, default=1)
    unit_price = Column(Float, nullable=False, default=0)
    amount = Column(Float, nullable=False, default=0)  # quantity * unit_price

    bill = relationship("Bill", back_populates="details")
