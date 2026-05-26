from pydantic import BaseModel, Field


class PublicPaymentLookupRequest(BaseModel):
    phone: str = Field(..., min_length=8, max_length=30)
