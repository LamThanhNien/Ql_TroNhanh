"""Requests router — thin layer delegating to command/query handlers."""

from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import AuditActor, get_audit_actor, get_current_user, get_uow, require_role
from app.api.request_serializers import serialize_request, serialize_requests
from app.application.commands.requests.crud import (
    CreateRequestCommand, CreateRequestHandler,
    UpdateRequestStatusCommand, UpdateRequestStatusHandler,
)
from app.application.queries.requests.get_requests import (
    GetRequestHandler, GetRequestQuery, GetRequestsHandler, GetRequestsQuery,
)
from app.application.unit_of_work import IUnitOfWork
from app.domain.exceptions import DomainError, NotFoundError
from app.schemas.common import APIResponse, PaginationMeta
from app.schemas.request import RequestCreate, RequestStatusUpdate
from app.utils.error_messages import exception_to_user_message

router = APIRouter(prefix="/requests", tags=["Requests"])


@router.get("")
async def list_requests(
    page: int = 1, page_size: int = 20, status: int | None = None,
    user=Depends(require_role(0, 1)), uow: IUnitOfWork = Depends(get_uow),
):
    result = await GetRequestsHandler(uow).handle(GetRequestsQuery(
        page=page, page_size=page_size, status=status,
    ))
    total_pages = (result.total + page_size - 1) // page_size
    return APIResponse(
        data=await serialize_requests(result.requests, uow),
        pagination=PaginationMeta(page=page, page_size=page_size, total_items=result.total, total_pages=total_pages),
    )


@router.get("/{request_id}")
async def get_request(request_id: int, user=Depends(get_current_user), uow: IUnitOfWork = Depends(get_uow)):
    try:
        req = await GetRequestHandler(uow).handle(GetRequestQuery(request_id=request_id))
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Yêu cầu không tồn tại")
    return APIResponse(data=await serialize_request(req, uow))


@router.post("")
async def create_request(
    data: RequestCreate, user=Depends(get_current_user),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    # Get customer for this user
    customer = await uow.customers.find_by_account_id(user.account_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin khách thuê")

    req = await CreateRequestHandler(uow).handle(CreateRequestCommand(
        customer_id=customer.customer_id,
        room_id=data.room_id,
        content=data.content,
        actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
    ))
    return APIResponse(
        message="Gửi yêu cầu thành công",
        data=await serialize_request(req, uow),
    )


@router.patch("/{request_id}/status")
async def update_status(
    request_id: int, data: RequestStatusUpdate,
    user=Depends(require_role(0, 1)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        await UpdateRequestStatusHandler(uow).handle(UpdateRequestStatusCommand(
            request_id=request_id, status=data.status, response=data.response,
            actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        ))
    except (NotFoundError, DomainError) as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))
    return APIResponse(message="Cập nhật trạng thái thành công")
