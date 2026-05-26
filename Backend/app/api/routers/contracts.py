"""Contracts router — thin layer delegating to command/query handlers."""

from fastapi import APIRouter, Depends, HTTPException, Request

from app.api.contract_serializers import serialize_contract, serialize_contracts
from app.api.dependencies import AuditActor, get_audit_actor, get_current_user, get_uow, require_role
from app.application.commands.contracts.cancel_contract import CancelContractCommand, CancelContractHandler
from app.application.commands.contracts.delete_contract import DeleteContractCommand, DeleteContractHandler
from app.application.commands.contracts.create_contract import CreateContractCommand, CreateContractHandler
from app.application.commands.contracts.renew_contract import RenewContractCommand, RenewContractHandler
from app.application.commands.contracts.sign_contract import SignContractCommand, SignContractHandler
from app.application.commands.contracts.terminate_contract import TerminateContractCommand, TerminateContractHandler
from app.application.commands.contracts.update_contract import UpdateContractCommand, UpdateContractHandler
from app.application.commands.contracts.verify_signature import VerifySignatureCommand, VerifySignatureHandler
from app.application.commands.contracts.resend_otp import ResendOTPCommand, ResendOTPHandler
from app.application.queries.contracts.get_contracts import GetContractsHandler, GetContractsQuery
from app.application.queries.contracts.get_expiring import GetExpiringContractsHandler, GetExpiringContractsQuery
from app.application.queries.contracts.get_signature_status import GetSignatureStatusHandler, GetSignatureStatusQuery
from app.application.queries.contracts.verify_content_hash import VerifyContentHashHandler, VerifyContentHashQuery
from app.application.services.otp_service import OTPService
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.account import Account
from app.domain.entities.contract_signature import ContractSignature
from app.domain.exceptions import ConflictError, DomainError, NotFoundError
from app.infrastructure.notifications.sms_notifier import SMSNotifier
from app.schemas.common import APIResponse, PaginationMeta
from app.schemas.contract import ContractCreate, ContractRenew, ContractUpdate, SignContractRequest, VerifySignatureRequest
from app.utils.error_messages import exception_to_user_message

router = APIRouter(prefix="/contracts", tags=["Contracts"])


async def _ensure_contract_access(contract_id: int, user: Account, uow: IUnitOfWork):
    contract = await uow.contracts.get(contract_id)
    if not contract:
        raise HTTPException(status_code=404, detail="Hợp đồng không tồn tại")

    if user.role != Account.ROLE_TENANT:
        return contract

    customer = await uow.customers.get(contract.customer_id)
    if not customer or customer.account_id != user.account_id:
        raise HTTPException(status_code=403, detail="Không có quyền truy cập hợp đồng này")
    return contract


@router.get("")
async def list_contracts(
    page: int = 1, page_size: int = 20, status: int | None = None,
    user=Depends(require_role(0, 1)), uow: IUnitOfWork = Depends(get_uow),
):
    result = await GetContractsHandler(uow).handle(GetContractsQuery(
        page=page, page_size=page_size, status=status,
    ))
    total_pages = (result.total + page_size - 1) // page_size
    return APIResponse(
        data=await serialize_contracts(result.contracts, uow),
        pagination=PaginationMeta(page=page, page_size=page_size, total_items=result.total, total_pages=total_pages),
    )


@router.get("/expiring")
async def get_expiring(user=Depends(require_role(0, 1)), uow: IUnitOfWork = Depends(get_uow)):
    contracts = await GetExpiringContractsHandler(uow).handle(GetExpiringContractsQuery(within_days=30))
    return APIResponse(data=await serialize_contracts(contracts, uow))


@router.get("/{contract_id}")
async def get_contract(contract_id: int, user=Depends(get_current_user), uow: IUnitOfWork = Depends(get_uow)):
    contract = await _ensure_contract_access(contract_id, user, uow)
    return APIResponse(data=await serialize_contract(contract, uow))


@router.get("/{contract_id}/verify-hash")
async def verify_content_hash(
    contract_id: int,
    user=Depends(require_role(0, 1)),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        result = await VerifyContentHashHandler(uow).handle(VerifyContentHashQuery(contract_id=contract_id))
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Hợp đồng không tồn tại")
    return APIResponse(data={
        "contract_id": result.contract_id,
        "stored_hash": result.stored_hash,
        "computed_hash": result.computed_hash,
        "valid": result.valid,
        "version": result.version,
    })


@router.get("/{contract_id}/signature-status")
async def get_signature_status(contract_id: int, user=Depends(get_current_user), uow: IUnitOfWork = Depends(get_uow)):
    await _ensure_contract_access(contract_id, user, uow)
    try:
        result = await GetSignatureStatusHandler(uow).handle(GetSignatureStatusQuery(contract_id=contract_id))
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Hợp đồng không tồn tại")
    return APIResponse(data={
        "contract_id": result.contract_id,
        "contract_status": result.contract_status,
        "landlord_signed": result.landlord_signed,
        "tenant_signed": result.tenant_signed,
    })


@router.post("")
async def create_contract(
    data: ContractCreate, user=Depends(require_role(0, 1)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        contract = await CreateContractHandler(uow).handle(CreateContractCommand(
            customer_id=data.customer_id, room_id=data.room_id,
            start_date=str(data.start_date), end_date=str(data.end_date),
            deposit=data.deposit,
            note=data.note,
            tax_mode=data.tax_mode or "LANDLORD_BEARS",
            actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        ))
    except (NotFoundError, ConflictError, DomainError) as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))
    return APIResponse(
        message="Tạo hợp đồng thành công",
        data=await serialize_contract(contract, uow),
    )


@router.put("/{contract_id}")
async def update_contract(
    contract_id: int, data: ContractUpdate,
    user=Depends(require_role(0, 1)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        updates = data.model_dump(exclude_unset=True)
        # Convert date objects to strings for the command
        for key in ("start_date", "end_date"):
            if key in updates and updates[key] is not None:
                updates[key] = str(updates[key])
        contract = await UpdateContractHandler(uow).handle(UpdateContractCommand(
            contract_id=contract_id, **updates,
            actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        ))
    except (NotFoundError, DomainError) as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))
    return APIResponse(
        message="Cập nhật hợp đồng thành công",
        data=await serialize_contract(contract, uow),
    )


@router.patch("/{contract_id}/terminate")
async def terminate_contract(
    contract_id: int, user=Depends(require_role(0, 1)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        await TerminateContractHandler(uow).handle(TerminateContractCommand(
            contract_id=contract_id,
            actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        ))
    except (NotFoundError, DomainError) as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))
    return APIResponse(message="Kết thúc hợp đồng thành công")


@router.patch("/{contract_id}/renew")
async def renew_contract(
    contract_id: int, data: ContractRenew,
    user=Depends(require_role(0, 1)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        contract = await RenewContractHandler(uow).handle(RenewContractCommand(
            contract_id=contract_id,
            new_end_date=str(data.new_end_date),
            new_price=data.new_price,
            actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        ))
    except (NotFoundError, DomainError) as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))
    return APIResponse(
        message="Gia hạn hợp đồng thành công",
        data=await serialize_contract(contract, uow),
    )


@router.delete("/{contract_id}")
async def delete_contract(
    contract_id: int, user=Depends(require_role(0)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        await DeleteContractHandler(uow).handle(DeleteContractCommand(
            contract_id=contract_id,
            actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        ))
    except (NotFoundError, DomainError) as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))
    return APIResponse(message="Xóa hợp đồng thành công")


@router.patch("/{contract_id}/cancel")
async def cancel_contract(
    contract_id: int, user=Depends(require_role(0)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        await CancelContractHandler(uow).handle(CancelContractCommand(
            contract_id=contract_id,
            actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        ))
    except (NotFoundError, DomainError) as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))
    return APIResponse(message="Hủy hợp đồng thành công")


# ── Signing endpoints ────────────────────────────────────────────────────────


def _signer_role(user) -> int:
    """Map account role → signer role. Admin/Landlord=1, Tenant=2."""
    return ContractSignature.ROLE_TENANT if user.role == 2 else ContractSignature.ROLE_LANDLORD


@router.post("/{contract_id}/sign")
async def sign_contract(
    contract_id: int,
    data: SignContractRequest,
    request: Request,
    user=Depends(get_current_user),
    uow: IUnitOfWork = Depends(get_uow),
):
    await _ensure_contract_access(contract_id, user, uow)
    otp_service = OTPService()
    sms_notifier = SMSNotifier()
    handler = SignContractHandler(uow, otp_service, sms_notifier)
    signer_role = _signer_role(user)
    try:
        await handler.handle(SignContractCommand(
            contract_id=contract_id,
            signer_id=user.account_id,
            signer_role=signer_role,
            signature_image=data.signature_image,
            signer_ip=request.client.host if request.client else "unknown",
            signer_user_agent=request.headers.get("user-agent", ""),
            actor_username=user.username,
        ))
    except (NotFoundError, DomainError) as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))

    # Save landlord signature to profile for auto-sign on future contracts
    if signer_role == ContractSignature.ROLE_LANDLORD:
        profile = await uow.landlord_profile.get_singleton()
        if profile and not profile.signature_image:
            profile.signature_image = data.signature_image
            await uow.landlord_profile.upsert(profile)
            await uow.commit()

    return APIResponse(message="Đã gửi mã OTP xác thực chữ ký")


@router.post("/{contract_id}/verify-signature")
async def verify_signature(
    contract_id: int,
    data: VerifySignatureRequest,
    request: Request,
    user=Depends(get_current_user),
    uow: IUnitOfWork = Depends(get_uow),
):
    await _ensure_contract_access(contract_id, user, uow)
    otp_service = OTPService()
    handler = VerifySignatureHandler(uow, otp_service)
    try:
        contract = await handler.handle(VerifySignatureCommand(
            contract_id=contract_id,
            signer_id=user.account_id,
            otp_code=data.otp_code,
            actor_username=user.username,
            actor_ip=request.client.host if request.client else None,
        ))
    except (NotFoundError, DomainError) as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))
    return APIResponse(
        message="Xác thực chữ ký thành công",
        data=await serialize_contract(contract, uow),
    )


@router.post("/{contract_id}/auto-sign")
async def auto_sign_contract(
    contract_id: int,
    request: Request,
    user=Depends(require_role(0, 1)),
    uow: IUnitOfWork = Depends(get_uow),
):
    """Auto-sign a contract using the landlord's saved signature."""
    profile = await uow.landlord_profile.get_singleton()
    if not profile or not profile.signature_image:
        raise HTTPException(status_code=400, detail="Chưa có chữ ký lưu trữ. Vui lòng ký lần đầu thủ công.")

    otp_service = OTPService()
    sms_notifier = SMSNotifier()
    handler = SignContractHandler(uow, otp_service, sms_notifier)
    try:
        await handler.handle(SignContractCommand(
            contract_id=contract_id,
            signer_id=user.account_id,
            signer_role=ContractSignature.ROLE_LANDLORD,
            signature_image=profile.signature_image,
            signer_ip=request.client.host if request.client else "unknown",
            signer_user_agent=request.headers.get("user-agent", ""),
            actor_username=user.username,
        ))
    except (NotFoundError, DomainError) as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))
    return APIResponse(message="Đã gửi mã OTP xác thực chữ ký (tự động)")


@router.post("/{contract_id}/resend-otp")
async def resend_otp(
    contract_id: int,
    user=Depends(get_current_user),
    uow: IUnitOfWork = Depends(get_uow),
):
    await _ensure_contract_access(contract_id, user, uow)
    otp_service = OTPService()
    sms_notifier = SMSNotifier()
    handler = ResendOTPHandler(uow, otp_service, sms_notifier)
    try:
        await handler.handle(ResendOTPCommand(
            contract_id=contract_id,
            signer_id=user.account_id,
        ))
    except (NotFoundError, DomainError) as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))
    return APIResponse(message="Đã gửi lại mã OTP")
