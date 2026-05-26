"""Landlord CA certificate management — upload / view metadata / delete."""

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app.api.dependencies import AuditActor, get_audit_actor, get_uow, require_role
from app.application.commands.landlord_certificate.delete_certificate import (
    DeleteCertificateCommand,
    DeleteCertificateHandler,
)
from app.application.commands.landlord_certificate.upload_certificate import (
    UploadCertificateCommand,
    UploadCertificateHandler,
)
from app.application.unit_of_work import IUnitOfWork
from app.domain.exceptions import DomainError, NotFoundError
from app.schemas.common import APIResponse
from app.utils.error_messages import exception_to_user_message


router = APIRouter(prefix="/landlord/certificate", tags=["Landlord Certificate"])


def _cert_dict(c) -> dict:
    return {
        "cert_id": c.cert_id,
        "account_id": c.landlord_account_id,
        "subject_dn": c.cert_subject_dn,
        "issuer_dn": c.cert_issuer_dn,
        "serial": c.cert_serial,
        "valid_from": str(c.cert_valid_from) if c.cert_valid_from else None,
        "valid_to": str(c.cert_valid_to) if c.cert_valid_to else None,
        "uploaded_at": str(c.uploaded_at) if c.uploaded_at else None,
        # NEVER expose cert_path or cert_password_encrypted
    }


@router.get("")
async def get_my_cert(
    user=Depends(require_role(0, 1)),
    uow: IUnitOfWork = Depends(get_uow),
):
    cert = await uow.landlord_certificates.get_for_account(user.account_id)
    if not cert:
        return APIResponse(data=None)
    return APIResponse(data=_cert_dict(cert))


@router.post("")
async def upload_cert(
    file: UploadFile = File(...),
    password: str = Form(...),
    user=Depends(require_role(0, 1)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    if not file.filename or not (file.filename.lower().endswith((".p12", ".pfx"))):
        raise HTTPException(status_code=400, detail="File phải có định dạng .p12 hoặc .pfx")
    p12_bytes = await file.read()
    if not p12_bytes:
        raise HTTPException(status_code=400, detail="File trống")
    try:
        saved = await UploadCertificateHandler(uow).handle(UploadCertificateCommand(
            account_id=user.account_id,
            p12_bytes=p12_bytes,
            password=password,
            actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        ))
    except DomainError as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))
    return APIResponse(message="Đã tải lên chứng thư số", data=_cert_dict(saved))


@router.delete("")
async def delete_cert(
    user=Depends(require_role(0, 1)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        await DeleteCertificateHandler(uow).handle(DeleteCertificateCommand(
            account_id=user.account_id,
            actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        ))
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Không tìm thấy chứng thư")
    return APIResponse(message="Đã xóa chứng thư số")
