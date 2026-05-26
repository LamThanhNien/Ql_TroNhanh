"""Services router — thin layer delegating to command/query handlers."""

from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import AuditActor, get_audit_actor, get_current_user, get_uow, require_role
from app.application.commands.services.crud import (
    CreateServiceCommand, CreateServiceHandler,
    DeleteServiceCommand, DeleteServiceHandler,
    UpdateServiceCommand, UpdateServiceHandler,
)
from app.application.queries.services.get_services import (
    GetServiceHandler, GetServiceQuery, GetServicesHandler, GetServicesQuery,
)
from app.application.unit_of_work import IUnitOfWork
from app.domain.exceptions import NotFoundError
from app.schemas.common import APIResponse, PaginationMeta
from app.schemas.service import ServiceCreate, ServiceUpdate

router = APIRouter(prefix="/services", tags=["Services"])


def _service_dict(s):
    return {
        "service_id": s.service_id, "service_name": s.service_name,
        "unit_price": s.unit_price, "unit": s.unit,
        "description": s.description,
        "created_date": str(s.created_date) if s.created_date else None,
    }


@router.get("")
async def list_services(
    page: int = 1, page_size: int = 100, search: str | None = None,
    user=Depends(get_current_user), uow: IUnitOfWork = Depends(get_uow),
):
    result = await GetServicesHandler(uow).handle(GetServicesQuery(
        page=page, page_size=page_size, search=search,
    ))
    return APIResponse(data=[_service_dict(s) for s in result.services])


@router.get("/{service_id}")
async def get_service(service_id: int, user=Depends(get_current_user), uow: IUnitOfWork = Depends(get_uow)):
    try:
        service = await GetServiceHandler(uow).handle(GetServiceQuery(service_id=service_id))
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Dịch vụ không tồn tại")
    return APIResponse(data=_service_dict(service))


@router.post("")
async def create_service(
    data: ServiceCreate, user=Depends(require_role(0, 1)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    service = await CreateServiceHandler(uow).handle(CreateServiceCommand(
        service_name=data.service_name, unit_price=data.unit_price,
        unit=data.unit, description=getattr(data, "description", None),
        actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
    ))
    return APIResponse(message="Tạo dịch vụ thành công", data=_service_dict(service))


@router.put("/{service_id}")
async def update_service(
    service_id: int, data: ServiceUpdate,
    user=Depends(require_role(0, 1)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        service = await UpdateServiceHandler(uow).handle(UpdateServiceCommand(
            service_id=service_id, **data.model_dump(exclude_unset=True),
            actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        ))
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Dịch vụ không tồn tại")
    return APIResponse(message="Cập nhật dịch vụ thành công", data=_service_dict(service))


@router.delete("/{service_id}")
async def delete_service(
    service_id: int, user=Depends(require_role(0)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        await DeleteServiceHandler(uow).handle(DeleteServiceCommand(
            service_id=service_id,
            actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        ))
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Dịch vụ không tồn tại")
    return APIResponse(message="Xóa dịch vụ thành công")
