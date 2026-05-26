from pydantic import BaseModel
from datetime import date, datetime


class BillGenerate(BaseModel):
    month: int
    year: int


class BillCreate(BaseModel):
    contract_id: int
    month: int
    year: int
    total_amount: float = 0
    due_date: date | None = None


class BillUpdate(BaseModel):
    total_amount: float | None = None
    due_date: date | None = None
    paid: int | None = None


class BillDetailResponse(BaseModel):
    detail_id: int
    type: str
    description: str | None = None
    quantity: float
    unit_price: float
    amount: float

    model_config = {"from_attributes": True}


class BillResponse(BaseModel):
    bill_id: int
    contract_id: int
    month: int
    year: int
    total_amount: float
    due_date: date | None = None
    paid: int
    created_date: datetime | None = None
    details: list[BillDetailResponse] = []

    model_config = {"from_attributes": True}
