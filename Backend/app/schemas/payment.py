from pydantic import BaseModel
from datetime import datetime


class PaymentCreate(BaseModel):
    bill_id: int
    amount_paid: float
    payment_method: str | None = None
    note: str | None = None


class PaymentUpdate(BaseModel):
    amount_paid: float | None = None
    payment_method: str | None = None
    status: int | None = None
    note: str | None = None


class PaymentResponse(BaseModel):
    payment_id: int
    bill_id: int
    amount_paid: float
    payment_method: str | None = None
    status: int
    transaction_ref: str | None = None
    note: str | None = None
    created_date: datetime | None = None

    model_config = {"from_attributes": True}
