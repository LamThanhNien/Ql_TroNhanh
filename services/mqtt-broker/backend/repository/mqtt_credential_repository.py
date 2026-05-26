from typing import Optional

import bcrypt
from sqlalchemy.orm import Session

from models.mqtt_credential import MQTTCredential


def hash_password(plaintext: str) -> str:
    return bcrypt.hashpw(plaintext.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plaintext: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plaintext.encode("utf-8"), hashed.encode("utf-8"))
    except ValueError:
        return False


def get_by_username(session: Session, username: str) -> Optional[MQTTCredential]:
    return session.query(MQTTCredential).filter_by(username=username).one_or_none()


def create(session: Session, device_id: str, username: str, password: str) -> MQTTCredential:
    cred = MQTTCredential(
        device_id=device_id,
        username=username,
        password_hash=hash_password(password),
    )
    session.add(cred)
    session.commit()
    return cred
