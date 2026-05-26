"""Tenant portal router — thin layer delegating to query/command handlers."""

from fastapi import APIRouter, Depends, HTTPException, Request

from app.api.contract_serializers import serialize_contracts
from app.api.dependencies import get_uow, require_role
from app.database import async_session
from app.application.commands.contracts.sign_contract import SignContractCommand, SignContractHandler
from app.application.commands.contracts.verify_signature import VerifySignatureCommand, VerifySignatureHandler
from app.application.commands.customers.update_customer import UpdateCustomerCommand, UpdateCustomerHandler
from app.application.commands.requests.crud import CreateRequestCommand, CreateRequestHandler
from app.application.services.otp_service import OTPService
from app.application.queries.tenant.get_my_bills import (
    GetMyBillDetailHandler, GetMyBillDetailQuery,
    GetMyBillsHandler, GetMyBillsQuery,
)
from app.application.queries.tenant.get_my_contracts import GetMyContractsHandler, GetMyContractsQuery
from app.application.queries.tenant.get_my_notifications import GetMyNotificationsHandler, GetMyNotificationsQuery
from app.application.queries.tenant.get_my_profile import GetMyProfileHandler, GetMyProfileQuery
from app.application.queries.tenant.get_my_requests import GetMyRequestsHandler, GetMyRequestsQuery
from app.application.queries.tenant.get_my_room import GetMyRoomHandler, GetMyRoomQuery
from app.application.queries.tenant.get_my_roommates import GetMyRoommatesHandler, GetMyRoommatesQuery
from app.application.queries.tenant.get_my_utilities import GetMyUtilitiesHandler, GetMyUtilitiesQuery
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.account import Account
from app.domain.entities.contract_signature import ContractSignature
from app.domain.exceptions import DomainError, NotFoundError
from app.infrastructure.notifications.sms_notifier import SMSNotifier
from app.schemas.common import APIResponse, PaginationMeta
from app.schemas.contract import SignContractRequest, VerifySignatureRequest
from app.schemas.request import RequestCreate
from app.utils.error_messages import exception_to_user_message
from app.utils.vietqr import build_vietqr_url, make_payment_content

router = APIRouter(prefix="/tenant", tags=["Tenant Portal"])


# ── Shared DB session dependency ──────────────────────────────────────────────

async def _get_db_session():
    async with async_session() as session:
        yield session


def _months_between(start, end):
    return (end.year - start.year) * 12 + (end.month - start.month)


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.get("/my-room")
async def get_my_room(user: Account = Depends(require_role(2)), uow: IUnitOfWork = Depends(get_uow)):
    try:
        result = await GetMyRoomHandler(uow).handle(GetMyRoomQuery(account_id=user.account_id))
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=exception_to_user_message(e))

    room = result.room
    contract = result.contract
    utility = result.current_utility

    return APIResponse(data={
        "room_id": room.room_id,
        "room_number": room.room_number,
        "price": room.price,
        "area": room.area,
        "description": room.description,
        "contract": {
            "contract_id": contract.contract_id,
            "start_date": str(contract.start_date),
            "end_date": str(contract.end_date),
            "deposit": contract.deposit,
            "status": contract.status,
        },
        "services": [{
            "name": s.service_name, "unit_price": s.unit_price, "unit": s.unit,
        } for s in result.services],
        "current_utility": {
            "month": utility.month, "year": utility.year,
            "electric_usage": max(0.0, utility.electric_end - utility.electric_start),
            "water_usage": max(0.0, utility.water_end - utility.water_start),
        } if utility else None,
    })


@router.get("/my-roommates")
async def get_my_roommates(user: Account = Depends(require_role(2)), uow: IUnitOfWork = Depends(get_uow)):
    try:
        result = await GetMyRoommatesHandler(uow).handle(GetMyRoommatesQuery(account_id=user.account_id))
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=exception_to_user_message(e))
    return APIResponse(data={
        "room_id": result.room_id,
        "room_number": result.room_number,
        "roommates": [{
            "customer_id": m.customer_id,
            "full_name": m.full_name,
            "phone_masked": m.phone_masked,
            "gender": m.gender,
            "birth_year": m.birth_year,
        } for m in result.roommates],
    })


@router.get("/my-contract")
async def get_my_contracts(user: Account = Depends(require_role(2)), uow: IUnitOfWork = Depends(get_uow)):
    try:
        contracts = await GetMyContractsHandler(uow).handle(GetMyContractsQuery(account_id=user.account_id))
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=exception_to_user_message(e))
    return APIResponse(data=await serialize_contracts(contracts, uow))


@router.get("/my-bills")
async def get_my_bills(
    page: int = 1, page_size: int = 20,
    user: Account = Depends(require_role(2)), uow: IUnitOfWork = Depends(get_uow),
):
    try:
        result = await GetMyBillsHandler(uow).handle(GetMyBillsQuery(
            account_id=user.account_id, page=page, page_size=page_size,
        ))
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=exception_to_user_message(e))
    total_pages = (result.total + page_size - 1) // page_size
    return APIResponse(
        data=[{
            "bill_id": b.bill_id, "month": b.month, "year": b.year,
            "total_amount": b.total_amount,
            "due_date": str(b.due_date) if b.due_date else None,
            "paid": b.paid,
        } for b in result.bills],
        pagination=PaginationMeta(page=page, page_size=page_size, total_items=result.total, total_pages=total_pages),
    )


@router.get("/my-bills/{bill_id}")
async def get_my_bill_detail(
    bill_id: int,
    user: Account = Depends(require_role(2)), uow: IUnitOfWork = Depends(get_uow),
):
    try:
        result = await GetMyBillDetailHandler(uow).handle(GetMyBillDetailQuery(
            account_id=user.account_id, bill_id=bill_id,
        ))
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Hóa đơn không tồn tại")
    bill = result.bill
    return APIResponse(data={
        "bill_id": bill.bill_id, "month": bill.month, "year": bill.year,
        "total_amount": bill.total_amount,
        "due_date": str(bill.due_date) if bill.due_date else None,
        "paid": bill.paid,
        "details": [{
            "type": d.type, "description": d.description,
            "quantity": d.quantity, "unit_price": d.unit_price, "amount": d.amount,
        } for d in (bill.details or [])],
        "payments": [{
            "payment_id": p.payment_id, "amount_paid": p.amount_paid,
            "payment_method": p.payment_method, "status": p.status,
            "created_date": str(p.created_date) if p.created_date else None,
        } for p in result.payments],
    })


@router.get("/my-requests")
async def get_my_requests(user: Account = Depends(require_role(2)), uow: IUnitOfWork = Depends(get_uow)):
    try:
        requests = await GetMyRequestsHandler(uow).handle(GetMyRequestsQuery(account_id=user.account_id))
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=exception_to_user_message(e))
    return APIResponse(data=[{
        "request_id": r.request_id, "room_id": r.room_id,
        "content": r.content, "status": r.status, "response": r.response,
        "created_date": str(r.created_date) if r.created_date else None,
    } for r in requests])


@router.post("/my-requests")
async def create_my_request(
    data: RequestCreate,
    user: Account = Depends(require_role(2)), uow: IUnitOfWork = Depends(get_uow),
):
    customer = await uow.customers.find_by_account_id(user.account_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin khách thuê")
    req = await CreateRequestHandler(uow).handle(CreateRequestCommand(
        customer_id=customer.customer_id,
        room_id=data.room_id,
        content=data.content,
    ))
    return APIResponse(message="Gửi yêu cầu thành công", data={
        "request_id": req.request_id, "content": req.content, "status": req.status,
    })


@router.get("/my-utilities")
async def get_my_utilities(user: Account = Depends(require_role(2)), uow: IUnitOfWork = Depends(get_uow)):
    try:
        readings = await GetMyUtilitiesHandler(uow).handle(GetMyUtilitiesQuery(account_id=user.account_id))
    except NotFoundError:
        return APIResponse(data=[])
    return APIResponse(data=[{
        "month": r.month, "year": r.year,
        "electric_start": r.electric_start, "electric_end": r.electric_end,
        "electric_usage": r.electric_end - r.electric_start,
        "water_start": r.water_start, "water_end": r.water_end,
        "water_usage": r.water_end - r.water_start,
    } for r in readings])


@router.get("/my-notifications")
async def get_my_notifications(
    page: int = 1, page_size: int = 20,
    user: Account = Depends(require_role(2)), uow: IUnitOfWork = Depends(get_uow),
):
    result = await GetMyNotificationsHandler(uow).handle(GetMyNotificationsQuery(
        account_id=user.account_id, page=page, page_size=page_size,
    ))
    total_pages = (result.total + page_size - 1) // page_size
    return APIResponse(
        data=[{
            "notification_id": n.notification_id,
            "title": n.title, "content": n.content,
            "type": n.type, "is_read": n.is_read,
            "created_date": str(n.created_date) if n.created_date else None,
        } for n in result.notifications],
        pagination=PaginationMeta(page=page, page_size=page_size, total_items=result.total, total_pages=total_pages),
    )


@router.get("/my-profile")
async def get_my_profile(user: Account = Depends(require_role(2)), uow: IUnitOfWork = Depends(get_uow)):
    try:
        result = await GetMyProfileHandler(uow).handle(GetMyProfileQuery(account_id=user.account_id))
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin khách thuê")
    c = result.customer
    return APIResponse(data={
        "customer_id": c.customer_id,
        "full_name": c.full_name, "phone": c.phone,
        "email": c.email,
        "cccd": c.cccd,
        "date_of_birth": c.date_of_birth,
        "gender": c.gender,
        "place_of_origin": c.place_of_origin,
        "address": c.permanent_address or c.address,
        "permanent_address": c.permanent_address or c.address,
        "username": result.username,
    })


@router.put("/my-profile")
async def update_my_profile(
    full_name: str | None = None, phone: str | None = None,
    email: str | None = None, address: str | None = None,
    date_of_birth: str | None = None,
    gender: str | None = None,
    place_of_origin: str | None = None,
    permanent_address: str | None = None,
    user: Account = Depends(require_role(2)), uow: IUnitOfWork = Depends(get_uow),
):
    customer = await uow.customers.find_by_account_id(user.account_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin khách thuê")

    await UpdateCustomerHandler(uow).handle(UpdateCustomerCommand(
        customer_id=customer.customer_id,
        full_name=full_name,
        phone=phone,
        email=email,
        address=address,
        date_of_birth=date_of_birth,
        gender=gender,
        place_of_origin=place_of_origin,
        permanent_address=permanent_address,
    ))
    return APIResponse(message="Cập nhật thông tin thành công")


# ── VietQR payment QR endpoint ───────────────────────────────────────────────


@router.get("/my-bills/{bill_id}/payment-qr")
async def get_bill_payment_qr(
    bill_id: int,
    user: Account = Depends(require_role(2)),
    uow: IUnitOfWork = Depends(get_uow),
):
    customer = await uow.customers.find_by_account_id(user.account_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin khách thuê")

    bill = await uow.bills.get_for_customer(bill_id, customer.customer_id)
    if not bill:
        raise HTTPException(status_code=404, detail="Hóa đơn không tồn tại")

    if bill.paid:
        return APIResponse(data={"paid": True, "qr_url": None, "payment_content": None})

    contract = await uow.contracts.get(bill.contract_id)
    room = await uow.rooms.get(contract.room_id) if contract else None
    cfg = await uow.config.get_config()

    if not cfg or not cfg.bank_short_code or not cfg.bank_account_number:
        return APIResponse(data={
            "paid": False, "qr_url": None,
            "payment_content": None,
            "message": "Chưa cấu hình thông tin ngân hàng",
        })

    payment_content = make_payment_content(
        room.room_number if room else str(bill.contract_id),
        bill.month, bill.year,
    )
    qr_url = build_vietqr_url(
        bank_short_code=cfg.bank_short_code,
        account_number=cfg.bank_account_number,
        account_name=cfg.bank_account_name or "",
        amount=int(bill.total_amount),
        add_info=payment_content,
    )

    return APIResponse(data={
        "paid": False,
        "qr_url": qr_url,
        "payment_content": payment_content,
        "amount": int(bill.total_amount),
        "bank_short_code": cfg.bank_short_code,
        "bank_account_number": cfg.bank_account_number,
        "bank_account_name": cfg.bank_account_name,
    })


# ── Tenant signing endpoints ─────────────────────────────────────────────────


@router.post("/my-contract/{contract_id}/sign")
async def tenant_sign_contract(
    contract_id: int,
    data: SignContractRequest,
    request: Request,
    user: Account = Depends(require_role(2)),
    uow: IUnitOfWork = Depends(get_uow),
):
    otp_service = OTPService()
    sms_notifier = SMSNotifier()
    handler = SignContractHandler(uow, otp_service, sms_notifier)
    try:
        await handler.handle(SignContractCommand(
            contract_id=contract_id,
            signer_id=user.account_id,
            signer_role=ContractSignature.ROLE_TENANT,
            signature_image=data.signature_image,
            signer_ip=request.client.host if request.client else "unknown",
            signer_user_agent=request.headers.get("user-agent", ""),
        ))
    except (NotFoundError, DomainError) as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))
    return APIResponse(message="Đã gửi mã OTP xác thực chữ ký")


@router.post("/my-contract/{contract_id}/verify-signature")
async def tenant_verify_signature(
    contract_id: int,
    data: VerifySignatureRequest,
    user: Account = Depends(require_role(2)),
    uow: IUnitOfWork = Depends(get_uow),
):
    otp_service = OTPService()
    handler = VerifySignatureHandler(uow, otp_service)
    try:
        contract = await handler.handle(VerifySignatureCommand(
            contract_id=contract_id,
            signer_id=user.account_id,
            otp_code=data.otp_code,
        ))
    except (NotFoundError, DomainError) as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))
    return APIResponse(message="Xác thực chữ ký thành công", data={
        "contract_id": contract.contract_id,
        "status": contract.status,
    })


# ── Contract preview endpoint ─────────────────────────────────────────────────


@router.get("/my-contract/{contract_id}/preview")
async def get_contract_preview(
    contract_id: int,
    user: Account = Depends(require_role(2)),
    uow: IUnitOfWork = Depends(get_uow),
):
    customer = await uow.customers.find_by_account_id(user.account_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin khách thuê")

    contract = await uow.contracts.find_for_customer(contract_id, customer.customer_id)
    if not contract:
        raise HTTPException(status_code=404, detail="Hợp đồng không tồn tại")

    room = await uow.rooms.get(contract.room_id)
    landlord = await uow.landlord_profile.get_singleton()

    # Calculate duration in months
    duration_months = 0
    if contract.start_date and contract.end_date:
        duration_months = _months_between(contract.start_date, contract.end_date)

    return APIResponse(data={
        "contract": {
            "contract_id": contract.contract_id,
            "start_date": str(contract.start_date),
            "end_date": str(contract.end_date),
            "deposit": contract.deposit,
            "status": contract.status,
            "note": contract.note,
            "duration_months": duration_months,
        },
        "room": {
            "room_id": room.room_id if room else None,
            "room_number": room.room_number if room else "",
            "price": room.price if room else 0,
            "area": room.area if room else None,
        },
        "tenant": {
            "full_name": customer.full_name,
            "cccd": customer.cccd,
            "address": customer.permanent_address or customer.address,
            "phone": customer.phone,
        },
        "landlord": {
            "full_name": landlord.full_name if landlord else None,
            "cccd": landlord.cccd if landlord else None,
            "cccd_issue_date": landlord.cccd_issue_date if landlord else None,
            "cccd_issue_place": landlord.cccd_issue_place if landlord else None,
            "address": (landlord.permanent_address or landlord.address) if landlord else None,
            "house_address": landlord.house_address if landlord else None,
        },
    })
