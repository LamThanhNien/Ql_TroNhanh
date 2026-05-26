from __future__ import annotations
from typing import Any
from pydantic import BaseModel


class StepUpdateRequest(BaseModel):
    next_step: int
    payload_patch: dict[str, Any]


class OnboardingSessionDTO(BaseModel):
    id: int
    landlord_account_id: int
    current_step: int
    payload: dict[str, Any]
    status: str
