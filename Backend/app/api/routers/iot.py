"""IoT device management router - bridges MQTT microservice with main system."""

from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import AuditActor, get_audit_actor, get_current_user, get_mqtt_client, get_uow, require_role
from app.application.commands.iot.assign_device import (
    AssignDeviceCommand, AssignDeviceHandler,
    UnassignDeviceCommand, UnassignDeviceHandler,
)
from app.application.commands.iot.auto_fill_readings import (
    AutoFillReadingsCommand, AutoFillReadingsHandler,
)
from app.application.commands.iot.toggle_service import (
    ToggleServiceCommand, ToggleServiceHandler,
)
from app.application.queries.iot.get_devices import (
    GetIotDeviceDetailHandler, GetIotDeviceDetailQuery,
    GetIotDevicesHandler, GetIotDevicesQuery,
)
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.account import Account
from app.domain.exceptions import ConflictError, NotFoundError
from app.infrastructure.iot.mqtt_service_client import MqttServiceClient
from app.schemas.common import APIResponse
from app.schemas.iot import IotAutoFillRequest, IotDeviceAssign, IotServiceToggle
from app.utils.error_messages import exception_to_user_message

router = APIRouter(prefix="/iot", tags=["IoT Devices"])


@router.get("/health")
async def iot_health(
    mqtt: MqttServiceClient = Depends(get_mqtt_client),
    _user=Depends(require_role(0, 1)),
):
    try:
        result = await mqtt.health_check()
        return APIResponse(data=result)
    except Exception:
        return APIResponse(
            success=False,
            message="Không thể kết nối tới dịch vụ IoT.",
            data={"status": "unreachable"},
        )


@router.get("/assignment-status")
async def assignment_status(
    user=Depends(require_role(0, 1)),
    uow: IUnitOfWork = Depends(get_uow),
):
    landlords, total = await uow.accounts.list(
        filters={"role": Account.ROLE_LANDLORD, "status": Account.STATUS_ACTIVE},
        page=1,
        page_size=1,
    )
    if total == 0 or not landlords:
        return APIResponse(data={"enabled": False, "reason": "no_landlord"})
    landlord = landlords[0]
    if landlord.iot_enabled != 1:
        return APIResponse(data={"enabled": False, "reason": "landlord_disabled"})
    return APIResponse(data={"enabled": True, "reason": None})


@router.get("/devices")
async def list_devices(
    uow: IUnitOfWork = Depends(get_uow),
    mqtt: MqttServiceClient = Depends(get_mqtt_client),
    _user=Depends(require_role(0, 1)),
):
    try:
        devices = await GetIotDevicesHandler(uow, mqtt).handle(GetIotDevicesQuery())
        return APIResponse(data=devices)
    except Exception:
        return APIResponse(
            success=False,
            message="Không thể tải danh sách thiết bị IoT. Vui lòng kiểm tra kết nối dịch vụ IoT.",
            data=[],
        )


@router.get("/devices/{device_id}")
async def get_device(
    device_id: str,
    uow: IUnitOfWork = Depends(get_uow),
    mqtt: MqttServiceClient = Depends(get_mqtt_client),
    _user=Depends(require_role(0, 1)),
):
    result = await GetIotDeviceDetailHandler(uow, mqtt).handle(
        GetIotDeviceDetailQuery(device_id=device_id)
    )
    if not result:
        raise HTTPException(status_code=404, detail="Thiết bị không tồn tại")
    return APIResponse(data=result)


@router.get("/devices/{device_id}/history")
async def get_device_history(
    device_id: str,
    limit: int = 100,
    start_time: str | None = None,
    end_time: str | None = None,
    mqtt: MqttServiceClient = Depends(get_mqtt_client),
    _user=Depends(require_role(0, 1)),
):
    records = await mqtt.get_device_history(device_id, limit, start_time, end_time)
    return APIResponse(data=records)


@router.get("/devices/{device_id}/alerts")
async def get_device_alerts(
    device_id: str,
    mqtt: MqttServiceClient = Depends(get_mqtt_client),
    _user=Depends(require_role(0, 1)),
):
    alerts = await mqtt.get_device_alerts(device_id)
    return APIResponse(data=alerts)


@router.post("/devices/assign")
async def assign_device(
    data: IotDeviceAssign,
    uow: IUnitOfWork = Depends(get_uow),
    audit: AuditActor = Depends(get_audit_actor),
    _user=Depends(require_role(0)),
):
    try:
        mapping = await AssignDeviceHandler(uow).handle(
            AssignDeviceCommand(
                device_id=data.device_id, room_id=data.room_id, label=data.label,
                actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
            )
        )
        return APIResponse(message="Gán thiết bị thành công", data={
            "id": mapping.id, "device_id": mapping.device_id,
            "room_id": mapping.room_id, "label": mapping.label,
        })
    except ConflictError as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=exception_to_user_message(e))


@router.patch("/devices/{device_id}/service")
async def toggle_service(
    device_id: str,
    data: IotServiceToggle,
    uow: IUnitOfWork = Depends(get_uow),
    audit: AuditActor = Depends(get_audit_actor),
    _user=Depends(require_role(0)),
):
    try:
        mapping = await ToggleServiceHandler(uow).handle(ToggleServiceCommand(
            device_id=device_id, enabled=data.enabled,
            actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        ))
        return APIResponse(
            message=("Đã bật dịch vụ IoT" if data.enabled else "Đã tắt dịch vụ IoT"),
            data={
                "device_id": mapping.device_id,
                "room_id": mapping.room_id,
                "service_enabled": mapping.service_enabled,
            },
        )
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=exception_to_user_message(e))


@router.delete("/devices/{device_id}/assign")
async def unassign_device(
    device_id: str,
    uow: IUnitOfWork = Depends(get_uow),
    audit: AuditActor = Depends(get_audit_actor),
    _user=Depends(require_role(0)),
):
    try:
        await UnassignDeviceHandler(uow).handle(UnassignDeviceCommand(
            device_id=device_id,
            actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        ))
        return APIResponse(message="Hủy gán thiết bị thành công")
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=exception_to_user_message(e))


@router.get("/cumulative")
async def get_cumulative(
    mqtt: MqttServiceClient = Depends(get_mqtt_client),
    uow: IUnitOfWork = Depends(get_uow),
    _user=Depends(require_role(0, 1)),
):
    try:
        cumulatives = await mqtt.get_cumulative_all()
    except Exception:
        return APIResponse(
            success=False,
            message="Không thể tải chỉ số IoT realtime. Vui lòng kiểm tra kết nối dịch vụ IoT.",
            data=[],
        )
    mappings = await uow.iot_device_maps.find_all_active()
    mapping_by_device = {m.device_id: m for m in mappings}

    for item in cumulatives:
        device_id = item.get("device_id", "")
        mapping = mapping_by_device.get(device_id)
        item["room_id"] = mapping.room_id if mapping else None
        if mapping:
            room = await uow.rooms.get(mapping.room_id)
            item["room_number"] = room.room_number if room else None
        else:
            item["room_number"] = None

    return APIResponse(data=cumulatives)


@router.get("/cumulative/{device_id}")
async def get_cumulative_device(
    device_id: str,
    mqtt: MqttServiceClient = Depends(get_mqtt_client),
    _user=Depends(require_role(0, 1)),
):
    result = await mqtt.get_cumulative_device(device_id)
    if not result:
        raise HTTPException(status_code=404, detail="Thiết bị không tìm thấy")
    return APIResponse(data=result)


@router.get("/aggregation")
async def get_aggregation(
    period: str = "hourly",
    device_id: str | None = None,
    mqtt: MqttServiceClient = Depends(get_mqtt_client),
    _user=Depends(require_role(0, 1)),
):
    if period not in ("hourly", "daily"):
        raise HTTPException(status_code=400, detail="Tham số period chỉ chấp nhận 'hourly' hoặc 'daily'")
    data = await mqtt.get_aggregation(device_id=device_id, period=period)
    return APIResponse(data=data)


@router.post("/auto-fill")
async def auto_fill_readings(
    data: IotAutoFillRequest,
    uow: IUnitOfWork = Depends(get_uow),
    mqtt: MqttServiceClient = Depends(get_mqtt_client),
    audit: AuditActor = Depends(get_audit_actor),
    _user=Depends(require_role(0)),
):
    results = await AutoFillReadingsHandler(uow, mqtt).handle(
        AutoFillReadingsCommand(
            month=data.month, year=data.year, device_id=data.device_id,
            actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        )
    )
    return APIResponse(
        message=f"Đã tự động điền {len(results)} bản ghi điện nước",
        data=[{
            "room_id": r.room_id, "room_number": r.room_number,
            "device_id": r.device_id,
            "electric_start": r.electric_start, "electric_end": r.electric_end,
            "water_start": r.water_start, "water_end": r.water_end,
            "status": r.status,
        } for r in results],
    )


@router.get("/mappings")
async def list_mappings(
    uow: IUnitOfWork = Depends(get_uow),
    _user=Depends(require_role(0, 1)),
):
    mappings = await uow.iot_device_maps.find_all_active()
    # Dedup by device_id — keep mapping with highest id (most recent)
    latest_by_device: dict[str, object] = {}
    for m in mappings:
        prev = latest_by_device.get(m.device_id)
        if prev is None or (m.id or 0) > (getattr(prev, "id", 0) or 0):
            latest_by_device[m.device_id] = m

    result = []
    for m in latest_by_device.values():
        room = await uow.rooms.get(m.room_id)
        result.append({
            "id": m.id, "device_id": m.device_id,
            "room_id": m.room_id,
            "room_number": room.room_number if room else None,
            "label": m.label, "is_active": m.is_active,
            "service_enabled": getattr(m, "service_enabled", True),
        })
    return APIResponse(data=result)


# ───── OTA proxy endpoints (admin only) ───────────────────────────────────────


def _mqtt_failure_response(result: dict, default_msg: str) -> APIResponse:
    code = result.get("status_code")
    body = result.get("body") or {}
    if code and 200 <= code < 300:
        return APIResponse(message=default_msg, data=body)
    err_msg = body.get("error") or body.get("message") or default_msg
    if code in (400, 409, 423):
        raise HTTPException(status_code=400, detail=err_msg)
    if code == 404:
        raise HTTPException(status_code=404, detail=err_msg)
    raise HTTPException(status_code=503, detail=f"Lỗi dịch vụ OTA: {err_msg}")


@router.post("/devices/{device_id}/ota/deploy")
async def ota_deploy(
    device_id: str,
    mqtt: MqttServiceClient = Depends(get_mqtt_client),
    _user=Depends(require_role(0)),
):
    try:
        result = await mqtt.ota_retrain_deploy(device_id)
    except Exception:
        raise HTTPException(status_code=503, detail="Không thể kết nối dịch vụ OTA")
    return _mqtt_failure_response(result, "Đã khởi động pipeline OTA")


@router.post("/devices/{device_id}/ota/rollback")
async def ota_rollback(
    device_id: str,
    mqtt: MqttServiceClient = Depends(get_mqtt_client),
    _user=Depends(require_role(0)),
):
    try:
        result = await mqtt.ota_rollback(device_id)
    except Exception:
        raise HTTPException(status_code=503, detail="Không thể kết nối dịch vụ OTA")
    return _mqtt_failure_response(result, "Đã gửi lệnh rollback firmware")


@router.post("/devices/{device_id}/ota/reset-status")
async def ota_reset_status(
    device_id: str,
    mqtt: MqttServiceClient = Depends(get_mqtt_client),
    _user=Depends(require_role(0)),
):
    try:
        result = await mqtt.ota_reset_status(device_id)
    except Exception:
        raise HTTPException(status_code=503, detail="Không thể kết nối dịch vụ OTA")
    return _mqtt_failure_response(result, "Đã reset trạng thái thiết bị")


@router.get("/devices/{device_id}/ota/deployments")
async def ota_list_deployments(
    device_id: str,
    mqtt: MqttServiceClient = Depends(get_mqtt_client),
    _user=Depends(require_role(0, 1)),
):
    try:
        data = await mqtt.ota_list_deployments(device_id)
    except Exception:
        return APIResponse(success=False, message="Không thể tải lịch sử OTA", data=None)
    if not data:
        return APIResponse(data={"device": None, "latest_version": None, "latest_deployment": None, "releases": []})
    return APIResponse(data=data)


@router.get("/ota/deployments/{deployment_id}")
async def ota_deployment_status(
    deployment_id: str,
    mqtt: MqttServiceClient = Depends(get_mqtt_client),
    _user=Depends(require_role(0, 1)),
):
    data = await mqtt.ota_deployment_status(deployment_id)
    if not data:
        raise HTTPException(status_code=404, detail="Không tìm thấy deployment")
    return APIResponse(data=data)
