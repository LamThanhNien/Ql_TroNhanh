"""Rooms router - room CRUD plus room image management."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

import aiofiles
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app.api.dependencies import AuditActor, get_audit_actor, get_current_user, get_uow, require_role
from app.application.commands.rooms.create_room import CreateRoomCommand, CreateRoomHandler
from app.application.commands.rooms.delete_room import DeleteRoomCommand, DeleteRoomHandler
from app.application.commands.rooms.update_room import UpdateRoomCommand, UpdateRoomHandler
from app.application.commands.rooms.update_room_status import UpdateRoomStatusCommand, UpdateRoomStatusHandler
from app.application.queries.rooms.get_available_rooms import GetAvailableRoomsHandler, GetAvailableRoomsQuery
from app.application.queries.rooms.get_room import GetRoomHandler, GetRoomQuery
from app.application.queries.rooms.get_room_tenants import (
    GetRoomTenantsHandler, GetRoomTenantsQuery,
)
from app.application.queries.rooms.get_rooms import GetRoomsHandler, GetRoomsQuery
from app.application.queries.rooms.get_rooms_with_status import (
    GetRoomsWithStatusHandler,
)
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.room_image import RoomImage
from app.domain.exceptions import ConflictError, DomainError, NotFoundError
from app.schemas.common import APIResponse, PaginationMeta
from app.schemas.room import RoomCreate, RoomStatusUpdate, RoomUpdate
from app.utils.error_messages import exception_to_user_message

router = APIRouter(prefix="/rooms", tags=["Rooms"])

ROOM_UPLOAD_DIR = Path("uploads") / "rooms"
ROOM_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def _image_url(file_path: str) -> str:
    normalized = file_path.replace("\\", "/")
    return f"/uploads/{normalized}"


def _image_dict(image) -> dict:
    return {
        "image_id": image.id,
        "file_name": image.file_name,
        "file_path": image.file_path,
        "image_url": _image_url(image.file_path),
        "is_primary": bool(image.is_primary),
        "created_date": str(image.created_date) if image.created_date else None,
    }


def _room_dict(room, images: list[dict] | None = None) -> dict:
    images = images or []
    primary_image = next((image for image in images if image["is_primary"]), None)
    return {
        "room_id": room.room_id,
        "room_number": room.room_number,
        "price": room.price,
        "area": room.area,
        "description": room.description,
        "status": room.status,
        "created_date": str(room.created_date) if room.created_date else None,
        "images": images,
        "primary_image_url": primary_image["image_url"] if primary_image else None,
    }


async def _get_room_images(uow, room_id: int):
    return await uow.room_images.list_by_room(room_id)


async def _get_room_images_map(uow, room_ids: list[int]) -> dict[int, list[dict]]:
    if not room_ids:
        return {}
    images = await uow.room_images.list_by_rooms(room_ids)
    grouped: dict[int, list[dict]] = {rid: [] for rid in room_ids}
    for img in images:
        grouped.setdefault(img.room_id, []).append(_image_dict(img))
    return grouped


async def _require_room(uow, room_id: int):
    room = await uow.rooms.get(room_id)
    if room is None:
        raise HTTPException(status_code=404, detail="Phòng không tồn tại")
    return room


async def _delete_file_if_exists(file_path: str) -> None:
    path = Path("uploads") / file_path
    if path.exists():
        path.unlink()


async def _serialize_room_images(uow, room_id: int) -> list[dict]:
    images = await uow.room_images.list_by_room(room_id)
    return [_image_dict(image) for image in images]


@router.get("")
async def list_rooms(
    page: int = 1,
    page_size: int = 20,
    status: int | None = None,
    search: str | None = None,
    min_price: float | None = None,
    max_price: float | None = None,
    include: str | None = None,
    user=Depends(require_role(0, 1)),
    uow: IUnitOfWork = Depends(get_uow),
):
    base_query = GetRoomsQuery(
        page=page,
        page_size=page_size,
        status=status,
        search=search,
        min_price=min_price,
        max_price=max_price,
    )

    if include == "status":
        enriched = await GetRoomsWithStatusHandler(uow).handle(base_query)
        room_ids = [v.room.room_id for v in enriched.items if v.room.room_id is not None]
        images_map = await _get_room_images_map(uow, room_ids)
        total_pages = (enriched.total + page_size - 1) // page_size
        return APIResponse(
            data=[
                {
                    **_room_dict(v.room, images_map.get(v.room.room_id, [])),
                    "current_tenant_name": v.current_tenant_name,
                    "current_contract_id": v.current_contract_id,
                    "has_unpaid_rent": v.has_unpaid_rent,
                    "unpaid_rent_amount": v.unpaid_rent_amount,
                }
                for v in enriched.items
            ],
            pagination=PaginationMeta(
                page=page, page_size=page_size,
                total_items=enriched.total, total_pages=total_pages,
            ),
        )

    result = await GetRoomsHandler(uow).handle(base_query)
    total_pages = (result.total + page_size - 1) // page_size
    room_ids = [room.room_id for room in result.rooms if room.room_id is not None]
    images_map = await _get_room_images_map(uow, room_ids)
    return APIResponse(
        data=[_room_dict(room, images_map.get(room.room_id, [])) for room in result.rooms],
        pagination=PaginationMeta(
            page=page,
            page_size=page_size,
            total_items=result.total,
            total_pages=total_pages,
        ),
    )


@router.get("/available")
async def list_available(
    user=Depends(get_current_user),
    uow: IUnitOfWork = Depends(get_uow),
):
    rooms = await GetAvailableRoomsHandler(uow).handle(GetAvailableRoomsQuery())
    room_ids = [room.room_id for room in rooms if room.room_id is not None]
    images_map = await _get_room_images_map(uow, room_ids)
    return APIResponse(
        data=[_room_dict(room, images_map.get(room.room_id, [])) for room in rooms]
    )


@router.get("/{room_id}")
async def get_room(
    room_id: int,
    user=Depends(get_current_user),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        room = await GetRoomHandler(uow).handle(GetRoomQuery(room_id=room_id))
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Phòng không tồn tại")
    images = await _serialize_room_images(uow, room_id)
    return APIResponse(data=_room_dict(room, images))


@router.get("/{room_id}/tenants")
async def list_room_tenants(
    room_id: int,
    user=Depends(require_role(0, 1)),
    uow: IUnitOfWork = Depends(get_uow),
):
    await _require_room(uow, room_id)
    tenants = await GetRoomTenantsHandler(uow).handle(GetRoomTenantsQuery(room_id=room_id))
    return APIResponse(data=[
        {
            "contract_id": t.contract_id,
            "customer_id": t.customer_id,
            "full_name": t.full_name,
            "phone": t.phone,
            "cccd": t.cccd,
            "status": t.status,
        } for t in tenants
    ])


@router.post("")
async def create_room(
    data: RoomCreate,
    user=Depends(require_role(0, 1)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        room = await CreateRoomHandler(uow).handle(
            CreateRoomCommand(
                room_number=data.room_number,
                price=data.price,
                area=data.area,
                description=data.description,
                actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
            )
        )
    except ConflictError as error:
        raise HTTPException(status_code=400, detail=exception_to_user_message(error))
    return APIResponse(message="Tạo phòng thành công", data=_room_dict(room, []))


@router.put("/{room_id}")
async def update_room(
    room_id: int,
    data: RoomUpdate,
    user=Depends(require_role(0, 1)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        room = await UpdateRoomHandler(uow).handle(
            UpdateRoomCommand(
                room_id=room_id, **data.model_dump(exclude_unset=True),
                actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
            )
        )
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Phòng không tồn tại")
    images = await _serialize_room_images(uow, room_id)
    return APIResponse(message="Cập nhật phòng thành công", data=_room_dict(room, images))


@router.delete("/{room_id}")
async def delete_room(
    room_id: int,
    user=Depends(require_role(0)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    image_paths = [image.file_path for image in await _get_room_images(uow, room_id)]
    try:
        await DeleteRoomHandler(uow).handle(DeleteRoomCommand(
            room_id=room_id,
            actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        ))
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Phòng không tồn tại")
    except ConflictError as error:
        raise HTTPException(status_code=400, detail=exception_to_user_message(error))

    for file_path in image_paths:
        await _delete_file_if_exists(file_path)

    return APIResponse(message="Xóa phòng thành công")


@router.patch("/{room_id}/status")
async def update_room_status(
    room_id: int,
    data: RoomStatusUpdate,
    user=Depends(require_role(0, 1)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        await UpdateRoomStatusHandler(uow).handle(
            UpdateRoomStatusCommand(
                room_id=room_id, status=data.status,
                actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
            )
        )
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Phòng không tồn tại")
    except DomainError as error:
        raise HTTPException(status_code=400, detail=exception_to_user_message(error))
    return APIResponse(message="Cập nhật trạng thái phòng thành công")


@router.get("/{room_id}/images")
async def list_room_images(
    room_id: int,
    user=Depends(require_role(0, 1)),
    uow: IUnitOfWork = Depends(get_uow),
):
    await _require_room(uow, room_id)
    return APIResponse(data=await _serialize_room_images(uow, room_id))


@router.post("/{room_id}/images")
async def upload_room_image(
    room_id: int,
    file: UploadFile = File(...),
    is_primary: bool = Form(False),
    user=Depends(require_role(0, 1)),
    uow: IUnitOfWork = Depends(get_uow),
):
    await _require_room(uow, room_id)

    if file.content_type and not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Chỉ chấp nhận tệp ảnh")

    existing_images = await _get_room_images(uow, room_id)
    should_be_primary = is_primary or len(existing_images) == 0

    suffix = Path(file.filename or "").suffix or ".jpg"
    generated_name = f"{uuid4().hex}{suffix}"
    relative_path = str(Path("rooms") / generated_name)
    target_path = ROOM_UPLOAD_DIR / generated_name

    async with aiofiles.open(target_path, "wb") as output:
        while chunk := await file.read(1024 * 1024):
            await output.write(chunk)

    await uow.room_images.add(RoomImage(
        id=None,
        room_id=room_id,
        file_name=file.filename or generated_name,
        file_path=relative_path,
        is_primary=should_be_primary,
    ))
    await uow.commit()

    return APIResponse(
        message="Tải ảnh phòng thành công",
        data=await _serialize_room_images(uow, room_id),
    )


@router.patch("/{room_id}/images/{image_id}/primary")
async def set_primary_room_image(
    room_id: int,
    image_id: int,
    user=Depends(require_role(0, 1)),
    uow: IUnitOfWork = Depends(get_uow),
):
    await _require_room(uow, room_id)
    try:
        await uow.room_images.set_primary(room_id, image_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Ảnh phòng không tồn tại")
    await uow.commit()
    return APIResponse(
        message="Cập nhật ảnh chính thành công",
        data=await _serialize_room_images(uow, room_id),
    )


@router.delete("/{room_id}/images/{image_id}")
async def delete_room_image(
    room_id: int,
    image_id: int,
    user=Depends(require_role(0, 1)),
    uow: IUnitOfWork = Depends(get_uow),
):
    await _require_room(uow, room_id)
    image = await uow.room_images.get(image_id)
    if image is None or image.room_id != room_id:
        raise HTTPException(status_code=404, detail="Ảnh phòng không tồn tại")

    file_path = image.file_path
    await uow.room_images.delete(image_id)
    await uow.commit()
    await _delete_file_if_exists(file_path)

    return APIResponse(
        message="Xóa ảnh phòng thành công",
        data=await _serialize_room_images(uow, room_id),
    )
