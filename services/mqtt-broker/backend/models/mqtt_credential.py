from sqlalchemy import Column, String, DateTime, func

from database.orm_models import Base


class MQTTCredential(Base):
    __tablename__ = "mqtt_credentials"

    device_id = Column(String, primary_key=True)
    username = Column(String, nullable=False, unique=True, index=True)
    password_hash = Column(String, nullable=False)
    revoked_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
