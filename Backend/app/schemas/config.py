from pydantic import BaseModel


class BrandingUpdate(BaseModel):
    website_name: str | None = None
    logo_url: str | None = None
    contact_phone: str | None = None
    contact_email: str | None = None
    address: str | None = None


class PaymentConfigUpdate(BaseModel):
    payment_api_key: str | None = None
    payment_secret_key: str | None = None
    payment_return_url: str | None = None
    momo_partner_code: str | None = None


class ConfigUpdate(BaseModel):
    website_name: str | None = None
    logo_url: str | None = None
    contact_phone: str | None = None
    contact_email: str | None = None
    address: str | None = None
    payment_api_key: str | None = None
    payment_secret_key: str | None = None
    payment_return_url: str | None = None
    momo_partner_code: str | None = None
    electric_price: int | None = None
    water_price: int | None = None


class ConfigResponse(BaseModel):
    config_id: int
    website_name: str | None = None
    logo_url: str | None = None
    contact_phone: str | None = None
    contact_email: str | None = None
    address: str | None = None
    electric_price: int | None = None
    water_price: int | None = None

    model_config = {"from_attributes": True}
