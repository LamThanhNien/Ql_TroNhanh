"""Auth router - thin layer delegating to command handlers."""

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.security import OAuth2PasswordRequestForm
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.api.dependencies import get_current_user, get_uow
from app.application.commands.auth.change_password import (
    ChangePasswordCommand,
    ChangePasswordHandler,
)
from app.application.commands.auth.login import LoginCommand, LoginHandler
from app.application.unit_of_work import IUnitOfWork
from app.config import get_settings
from app.domain.entities.account import Account
from app.domain.exceptions import AuthorizationError, DomainError, ForbiddenError
from app.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    RefreshTokenRequest,
    RegisterRequest,
)
from app.schemas.common import APIResponse
from app.utils.error_messages import exception_to_user_message
from app.utils.security import create_access_token, create_refresh_token, decode_token

router = APIRouter(prefix="/auth", tags=["Authentication"])
settings = get_settings()
limiter = Limiter(key_func=get_remote_address)
REGISTER_DISABLED_MESSAGE = "Tính năng đăng ký đã bị vô hiệu hóa"


def _serialize_user(user: Account, must_change_password: int | None = None) -> dict:
    return {
        "account_id": user.account_id,
        "username": user.username,
        "full_name": user.full_name,
        "phone": user.phone,
        "email": user.email,
        "cccd": user.cccd,
        "role": user.role,
        "status": user.status,
        "must_change_password": (
            must_change_password if must_change_password is not None
            else getattr(user, "must_change_password", 0)
        ),
    }


def _set_refresh_cookie(response: Response, refresh_token: str) -> None:
    response.set_cookie(
        key=settings.refresh_cookie_name,
        value=refresh_token,
        httponly=True,
        secure=settings.refresh_cookie_secure,
        samesite=settings.refresh_cookie_samesite,
        max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
        path=settings.refresh_cookie_path,
    )


def _clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(
        key=settings.refresh_cookie_name,
        path=settings.refresh_cookie_path,
        secure=settings.refresh_cookie_secure,
        samesite=settings.refresh_cookie_samesite,
    )


def _extract_refresh_token(
    request: Request, data: RefreshTokenRequest | None
) -> str | None:
    cookie_token = request.cookies.get(settings.refresh_cookie_name)
    if cookie_token:
        return cookie_token
    if data and data.refresh_token:
        return data.refresh_token
    return None


async def _login_account(username: str, password: str, uow: IUnitOfWork, actor_ip: str | None):
    try:
        return await LoginHandler(uow).handle(
            LoginCommand(username=username, password=password, actor_ip=actor_ip)
        )
    except ForbiddenError as e:
        raise HTTPException(status_code=403, detail=exception_to_user_message(e))
    except AuthorizationError as e:
        raise HTTPException(status_code=401, detail=exception_to_user_message(e))


def _request_ip(request: Request) -> str | None:
    fwd = request.headers.get("x-forwarded-for")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else None


@router.post("/login")
@limiter.limit("5/minute")
async def login(
    request: Request,
    data: LoginRequest,
    response: Response,
    uow: IUnitOfWork = Depends(get_uow),
):
    result = await _login_account(data.username, data.password, uow, _request_ip(request))

    _set_refresh_cookie(response, result.refresh_token)

    account = await uow.accounts.get(result.account_id)
    user_payload = (
        _serialize_user(account, must_change_password=result.must_change_password)
        if account is not None
        else {
            "account_id": result.account_id,
            "username": result.username,
            "full_name": result.full_name,
            "role": result.role,
            "must_change_password": result.must_change_password,
        }
    )

    return APIResponse(
        data={
            "access_token": result.access_token,
            "token_type": result.token_type,
            "expires_in": settings.access_token_expire_minutes * 60,
            "user": user_payload,
        }
    )


@router.post("/token")
@limiter.limit("5/minute")
async def oauth2_token(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    uow: IUnitOfWork = Depends(get_uow),
):
    result = await _login_account(form_data.username, form_data.password, uow, _request_ip(request))

    return {
        "access_token": result.access_token,
        "token_type": result.token_type,
    }


@router.post("/register")
@limiter.limit("3/minute")
async def register(
    request: Request,
    data: RegisterRequest,
    response: Response,
    uow: IUnitOfWork = Depends(get_uow),
):
    # Self-registration is disabled by design — landlords provision tenant
    # accounts. Return 404 so the route doesn't advertise itself to scrapers.
    raise HTTPException(status_code=404, detail=REGISTER_DISABLED_MESSAGE)


@router.post("/logout")
async def logout(response: Response, user: Account = Depends(get_current_user)):
    _clear_refresh_cookie(response)
    return APIResponse(message="Đăng xuất thành công")


@router.post("/refresh")
async def refresh_token_endpoint(
    request: Request,
    response: Response,
    data: RefreshTokenRequest | None = None,
):
    refresh_token = _extract_refresh_token(request, data)
    if not refresh_token:
        raise HTTPException(status_code=401, detail="Refresh token không hợp lệ")

    payload = decode_token(refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Refresh token không hợp lệ")

    token_data = {
        "sub": payload["sub"],
        "username": payload["username"],
        "role": payload["role"],
    }
    new_access = create_access_token(token_data)
    new_refresh = create_refresh_token(token_data)
    _set_refresh_cookie(response, new_refresh)

    return APIResponse(
        data={
            "access_token": new_access,
            "token_type": "bearer",
            "expires_in": settings.access_token_expire_minutes * 60,
        }
    )


@router.get("/me")
async def get_me(user: Account = Depends(get_current_user)):
    return APIResponse(data=_serialize_user(user))


@router.put("/change-password")
async def change_password(
    request: Request,
    data: ChangePasswordRequest,
    user: Account = Depends(get_current_user),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        await ChangePasswordHandler(uow).handle(
            ChangePasswordCommand(
                account_id=user.account_id,
                old_password=data.old_password,
                new_password=data.new_password,
                actor_ip=_request_ip(request),
            )
        )
    except DomainError as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))
    return APIResponse(message="Đổi mật khẩu thành công")
