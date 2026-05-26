from pydantic_settings import BaseSettings
from functools import lru_cache
from pydantic import field_validator


class Settings(BaseSettings):
    database_url: str
    secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7
    refresh_cookie_name: str = "refresh_token"
    refresh_cookie_secure: bool = True
    refresh_cookie_samesite: str = "strict"
    refresh_cookie_path: str = "/api/v1/auth"
    upload_dir: str = "uploads"
    mqtt_service_url: str = "http://localhost:5000"
    # Shared secret for the /cron/* endpoints. Cron driver (e.g. Dokploy) sends
    # this in the `X-Cron-Token` header. Leave blank to disable cron endpoints.
    cron_token: str = ""
    # Auto-cancel landlord-signed contracts the tenant never countersigns after
    # this many hours. Used by /cron/contracts.
    contract_sign_timeout_hours: int = 24

    model_config = {"env_file": ".env", "extra": "ignore"}

    @field_validator("secret_key")
    @classmethod
    def validate_secret_key(cls, value: str) -> str:
        secret = (value or "").strip()
        if len(secret) < 32:
            raise ValueError("SECRET_KEY must be at least 32 characters")

        lowered = secret.lower()
        weak_markers = (
            "your-super-secret-key-change-in-production",
            "change-in-production",
            "changeme",
            "default",
        )
        if any(marker in lowered for marker in weak_markers):
            raise ValueError("SECRET_KEY must not use a default/demo value")
        return secret


@lru_cache
def get_settings() -> Settings:
    return Settings()
