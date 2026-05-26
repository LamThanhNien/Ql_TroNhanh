"""Update config command + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.config import SystemConfig
from app.domain.exceptions import NotFoundError


@dataclass
class UpdateConfigCommand:
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None
    website_name: str | None = None
    logo_url: str | None = None
    contact_phone: str | None = None
    contact_email: str | None = None
    address: str | None = None
    payment_api_key: str | None = None
    payment_secret_key: str | None = None
    payment_return_url: str | None = None
    momo_partner_code: str | None = None
    bank_short_code: str | None = None
    bank_account_number: str | None = None
    bank_account_name: str | None = None
    sepay_webhook_token: str | None = None
    electric_price: int | None = None
    water_price: int | None = None
    tax_threshold_vnd: int | None = None
    tax_vat_rate: float | None = None
    tax_pit_rate: float | None = None
    tax_pit_basis: str | None = None
    tax_business_code: str | None = None
    tax_authority_name: str | None = None
    tax_authority_code: str | None = None
    tax_declaration_kind: str | None = None
    tax_declaration_supplement_no: int | None = None
    tax_business_address: str | None = None
    tax_business_district: str | None = None
    tax_business_province: str | None = None
    tax_law_reference: str | None = None
    meter_mode: str | None = None


class UpdateConfigHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: UpdateConfigCommand) -> SystemConfig:
        config = await self.uow.config.get_config()
        if not config:
            # Create default config if none exists
            config = SystemConfig(config_id=None)
            config = await self.uow.config.add(config)

        for field_name in (
            "website_name", "logo_url", "contact_phone", "contact_email",
            "address", "payment_api_key", "payment_secret_key",
            "payment_return_url", "momo_partner_code",
            "bank_short_code", "bank_account_number", "bank_account_name",
            "sepay_webhook_token",
            "electric_price", "water_price",
            "tax_threshold_vnd", "tax_vat_rate", "tax_pit_rate",
            "tax_pit_basis", "tax_business_code",
            "tax_authority_name", "tax_authority_code", "tax_declaration_kind",
            "tax_declaration_supplement_no", "tax_business_address",
            "tax_business_district", "tax_business_province",
            "tax_law_reference",
            "meter_mode",
        ):
            value = getattr(cmd, field_name)
            if value is not None:
                setattr(config, field_name, value)

        # Validate enumerated fields
        if config.tax_pit_basis not in ("EXCESS", "FULL"):
            from app.domain.exceptions import DomainError
            raise DomainError("tax_pit_basis phải là 'EXCESS' hoặc 'FULL'")
        if config.tax_business_code not in ("55203", "5520", "5590"):
            from app.domain.exceptions import DomainError
            raise DomainError(
                "tax_business_code phải là 55203, 5520 hoặc 5590. "
                "Mã 6810 (BĐS) không còn hỗ trợ."
            )
        if config.tax_declaration_kind not in ("FIRST", "SUPPLEMENT"):
            from app.domain.exceptions import DomainError
            raise DomainError("tax_declaration_kind phải là FIRST hoặc SUPPLEMENT")
        if config.meter_mode not in ("MANUAL", "IOT"):
            from app.domain.exceptions import DomainError
            raise DomainError("meter_mode phải là 'MANUAL' hoặc 'IOT'")

        saved = await self.uow.config.update(config)
        await AuditLogger(self.uow).log(
            action="UPDATE_CONFIG",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="config", target_id=saved.config_id,
            description="Cập nhật cấu hình hệ thống",
        )
        await self.uow.commit()
        return saved
