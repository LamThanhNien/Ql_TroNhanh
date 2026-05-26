"""SQLAlchemy implementation of IConfigRepository."""

from __future__ import annotations

from sqlalchemy import select

from app.domain.entities.config import SystemConfig as ConfigEntity
from app.domain.repositories.config_repository import IConfigRepository
from app.infrastructure.database.models.config import SystemConfig
from app.infrastructure.database.repositories.base import SqlAlchemyRepository


class SqlAlchemyConfigRepository(SqlAlchemyRepository[ConfigEntity], IConfigRepository):
    model_class = SystemConfig
    pk_field = "config_id"

    def _to_entity(self, model: SystemConfig) -> ConfigEntity:
        return ConfigEntity(
            config_id=model.config_id,
            website_name=model.website_name,
            logo_url=model.logo_url,
            contact_phone=model.contact_phone,
            contact_email=model.contact_email,
            address=model.address,
            payment_api_key=model.payment_api_key,
            payment_secret_key=model.payment_secret_key,
            payment_return_url=model.payment_return_url,
            momo_partner_code=model.momo_partner_code,
            bank_short_code=model.bank_short_code,
            bank_account_number=model.bank_account_number,
            bank_account_name=model.bank_account_name,
            sepay_webhook_token=model.sepay_webhook_token,
            electric_price=model.electric_price,
            water_price=model.water_price,
            tax_threshold_vnd=model.tax_threshold_vnd or 500_000_000,
            tax_vat_rate=model.tax_vat_rate or 0.05,
            tax_pit_rate=model.tax_pit_rate or 0.02,
            tax_pit_basis=model.tax_pit_basis or "EXCESS",
            tax_business_code=model.tax_business_code or "55203",
            tax_authority_name=model.tax_authority_name,
            tax_authority_code=model.tax_authority_code,
            tax_declaration_kind=model.tax_declaration_kind or "FIRST",
            tax_declaration_supplement_no=model.tax_declaration_supplement_no,
            tax_business_address=model.tax_business_address,
            tax_business_district=model.tax_business_district,
            tax_business_province=model.tax_business_province,
            tax_law_reference=model.tax_law_reference,
            meter_mode=model.meter_mode or "MANUAL",
            updated_date=model.updated_date,
        )

    def _to_model(self, entity: ConfigEntity) -> SystemConfig:
        return SystemConfig(
            website_name=entity.website_name,
            logo_url=entity.logo_url,
            contact_phone=entity.contact_phone,
            contact_email=entity.contact_email,
            address=entity.address,
            payment_api_key=entity.payment_api_key,
            payment_secret_key=entity.payment_secret_key,
            payment_return_url=entity.payment_return_url,
            momo_partner_code=entity.momo_partner_code,
            bank_short_code=entity.bank_short_code,
            bank_account_number=entity.bank_account_number,
            bank_account_name=entity.bank_account_name,
            sepay_webhook_token=entity.sepay_webhook_token,
            electric_price=entity.electric_price,
            water_price=entity.water_price,
            tax_threshold_vnd=entity.tax_threshold_vnd or 500_000_000,
            tax_vat_rate=entity.tax_vat_rate or 0.05,
            tax_pit_rate=entity.tax_pit_rate or 0.02,
            tax_pit_basis=entity.tax_pit_basis or "EXCESS",
            tax_business_code=entity.tax_business_code or "55203",
            tax_authority_name=entity.tax_authority_name,
            tax_authority_code=entity.tax_authority_code,
            tax_declaration_kind=entity.tax_declaration_kind or "FIRST",
            tax_declaration_supplement_no=entity.tax_declaration_supplement_no,
            tax_business_address=entity.tax_business_address,
            tax_business_district=entity.tax_business_district,
            tax_business_province=entity.tax_business_province,
            tax_law_reference=entity.tax_law_reference,
            meter_mode=entity.meter_mode or "MANUAL",
        )

    def _update_model(self, model: SystemConfig, entity: ConfigEntity):
        model.website_name = entity.website_name
        model.logo_url = entity.logo_url
        model.contact_phone = entity.contact_phone
        model.contact_email = entity.contact_email
        model.address = entity.address
        model.payment_api_key = entity.payment_api_key
        model.payment_secret_key = entity.payment_secret_key
        model.payment_return_url = entity.payment_return_url
        model.momo_partner_code = entity.momo_partner_code
        model.bank_short_code = entity.bank_short_code
        model.bank_account_number = entity.bank_account_number
        model.bank_account_name = entity.bank_account_name
        model.sepay_webhook_token = entity.sepay_webhook_token
        model.electric_price = entity.electric_price
        model.water_price = entity.water_price
        model.tax_threshold_vnd = entity.tax_threshold_vnd or 500_000_000
        model.tax_vat_rate = entity.tax_vat_rate or 0.05
        model.tax_pit_rate = entity.tax_pit_rate or 0.02
        model.tax_pit_basis = entity.tax_pit_basis or "EXCESS"
        model.tax_business_code = entity.tax_business_code or "55203"
        model.tax_authority_name = entity.tax_authority_name
        model.tax_authority_code = entity.tax_authority_code
        model.tax_declaration_kind = entity.tax_declaration_kind or "FIRST"
        model.tax_declaration_supplement_no = entity.tax_declaration_supplement_no
        model.tax_business_address = entity.tax_business_address
        model.tax_business_district = entity.tax_business_district
        model.tax_business_province = entity.tax_business_province
        model.tax_law_reference = entity.tax_law_reference
        model.meter_mode = entity.meter_mode or "MANUAL"

    async def get_config(self) -> ConfigEntity | None:
        """Per-landlord config. Falls back to admin global record (landlord_id IS NULL)
        when no landlord-specific row exists."""
        from app.utils.tenant_context import get_tenant_scope

        scope = get_tenant_scope()
        if scope and scope.landlord_account_id is not None:
            stmt = select(SystemConfig).where(
                SystemConfig.landlord_account_id == scope.landlord_account_id
            ).limit(1)
            result = await self.session.execute(stmt)
            model = result.scalars().first()
            if model:
                return self._to_entity(model)

        # Fallback: global config (admin or unauthenticated like public_payments)
        stmt = select(SystemConfig).where(SystemConfig.landlord_account_id.is_(None)).limit(1)
        result = await self.session.execute(stmt)
        model = result.scalars().first()
        return self._to_entity(model) if model else None
