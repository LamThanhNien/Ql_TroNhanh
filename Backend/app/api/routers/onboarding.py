"""Onboarding wizard router — legacy landlord import."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import get_uow, require_role
from app.application.commands.onboarding.commit_session import (
    CommitOnboardingSessionCommand,
    CommitOnboardingSessionHandler,
)
from app.application.commands.onboarding.start_session import (
    StartOnboardingSessionCommand,
    StartOnboardingSessionHandler,
)
from app.application.commands.onboarding.update_step import (
    UpdateOnboardingStepCommand,
    UpdateOnboardingStepHandler,
)
from app.application.unit_of_work import IUnitOfWork
from app.domain.exceptions import ConflictError, DomainError, NotFoundError
from app.schemas.common import APIResponse
from app.schemas.onboarding import OnboardingSessionDTO, StepUpdateRequest
from app.utils.error_messages import exception_to_user_message

router = APIRouter(prefix="/onboarding", tags=["Onboarding"])


def _to_dto(s) -> OnboardingSessionDTO:
    return OnboardingSessionDTO(
        id=s.id, landlord_account_id=s.landlord_account_id,
        current_step=s.current_step, payload=s.payload, status=s.status,
    )


@router.post("/start", status_code=201)
async def start(
    user=Depends(require_role(0, 1)),
    uow: IUnitOfWork = Depends(get_uow),
):
    session = await StartOnboardingSessionHandler(uow).handle(
        StartOnboardingSessionCommand(landlord_account_id=user.account_id)
    )
    return APIResponse(message="Onboarding session ready", data=_to_dto(session).model_dump())


@router.put("/{session_id}/step")
async def update_step(
    session_id: int,
    body: StepUpdateRequest,
    user=Depends(require_role(0, 1)),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        session = await UpdateOnboardingStepHandler(uow).handle(
            UpdateOnboardingStepCommand(
                session_id=session_id,
                landlord_account_id=user.account_id,
                next_step=body.next_step,
                payload_patch=body.payload_patch,
            )
        )
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Session không tồn tại")
    except DomainError as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))
    return APIResponse(message="Step cập nhật", data=_to_dto(session).model_dump())


@router.post("/{session_id}/commit")
async def commit(
    session_id: int,
    user=Depends(require_role(0, 1)),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        session = await CommitOnboardingSessionHandler(uow).handle(
            CommitOnboardingSessionCommand(
                session_id=session_id,
                landlord_account_id=user.account_id,
            )
        )
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Session không tồn tại")
    except (DomainError, ConflictError) as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))
    return APIResponse(message="Onboarding hoàn tất", data=_to_dto(session).model_dump())
