from pydantic import BaseModel
from datetime import date, datetime


class ContractCreate(BaseModel):
    customer_id: int
    room_id: int
    start_date: date
    end_date: date
    deposit: float = 0
    note: str | None = None
    tax_mode: str = "LANDLORD_BEARS"


class ContractUpdate(BaseModel):
    start_date: date | None = None
    end_date: date | None = None
    deposit: float | None = None
    note: str | None = None
    tax_mode: str | None = None


class ContractRenew(BaseModel):
    new_end_date: date
    new_price: float | None = None
    note: str | None = None


class SignContractRequest(BaseModel):
    signature_image: str  # base64 PNG


class VerifySignatureRequest(BaseModel):
    otp_code: str


class ContractResponse(BaseModel):
    contract_id: int
    customer_id: int
    room_id: int
    start_date: date
    end_date: date
    deposit: float
    status: int
    note: str | None = None
    tax_mode: str = "LANDLORD_BEARS"
    created_date: datetime | None = None

    model_config = {"from_attributes": True}
