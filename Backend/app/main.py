import asyncio
from datetime import date, timedelta
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.application.services.bootstrap_admin import ensure_bootstrap_admin_exists
from app.database import engine, async_session
from app.infrastructure.database.unit_of_work import SqlAlchemyUnitOfWork
from app.middleware.cors import setup_cors
import app.infrastructure.database.models  # noqa: F401 — register all ORM models with Base.metadata
from app.utils.exceptions import AppException, app_exception_handler
from app.utils.error_messages import extract_user_message_from_detail, normalize_http_exception_detail

from app.api.routers import (
    auth, accounts, rooms, services, customers,
    contracts, bills, payments, requests as requests_router,
    utilities as so_dien_nuoc, dashboard, config,
    notifications, tenant, landlord_profile, landlord_certificate,
    logs, iot, public_payments, residence, tax, onboarding,
    admin, cron,
)


async def _daily_cron_checks():
    """Run daily checks for overdue bills and expiring contracts."""
    while True:
        await asyncio.sleep(86400)  # 24 hours
        try:
            async with async_session() as db:
                from sqlalchemy import select, and_
                from app.infrastructure.database.models.bill import Bill
                from app.infrastructure.database.models.contract import Contract
                from app.infrastructure.database.models.customer import Customer
                from app.infrastructure.database.models.notification import Notification

                today = date.today()

                # Check overdue bills
                result = await db.execute(
                    select(Bill).where(and_(Bill.paid == 0, Bill.due_date < today))
                )
                overdue_bills = result.scalars().all()
                for bill in overdue_bills:
                    contract_result = await db.execute(
                        select(Contract).where(Contract.contract_id == bill.contract_id)
                    )
                    contract = contract_result.scalar_one_or_none()
                    if contract:
                        cust_result = await db.execute(
                            select(Customer).where(Customer.customer_id == contract.customer_id)
                        )
                        cust = cust_result.scalar_one_or_none()
                        if cust and cust.account_id:
                            db.add(Notification(
                                receiver_id=cust.account_id,
                                title=f"Hóa đơn tháng {bill.month}/{bill.year} đã quá hạn",
                                content=f"Hóa đơn tháng {bill.month}/{bill.year} đã quá hạn thanh toán. Vui lòng thanh toán sớm.",
                                type=1, reference_id=bill.bill_id,
                            ))

                # Check contracts expiring in 30 days
                from app.infrastructure.database.models.room import Room
                threshold = today + timedelta(days=30)
                expiring_result = await db.execute(
                    select(Contract).where(
                        and_(Contract.status == 0, Contract.end_date <= threshold, Contract.end_date >= today)
                    )
                )
                expiring_contracts = expiring_result.scalars().all()
                for contract in expiring_contracts:
                    cust_result = await db.execute(
                        select(Customer).where(Customer.customer_id == contract.customer_id)
                    )
                    cust = cust_result.scalar_one_or_none()
                    if cust and cust.account_id:
                        room_result = await db.execute(
                            select(Room).where(Room.room_id == contract.room_id)
                        )
                        room = room_result.scalar_one_or_none()
                        room_name = room.room_number if room else f"ID={contract.room_id}"
                        db.add(Notification(
                            receiver_id=cust.account_id,
                            title=f"Hợp đồng phòng {room_name} sắp hết hạn",
                            content=f"Hợp đồng phòng {room_name} sẽ hết hạn vào {contract.end_date}. Vui lòng liên hệ gia hạn.",
                            type=2, reference_id=contract.contract_id,
                        ))

                await db.commit()
        except Exception:
            pass  # Log in production


@asynccontextmanager
async def lifespan(app: FastAPI):
    import logging

    # Run Alembic migrations on startup
    import subprocess
    result = await asyncio.to_thread(
        subprocess.run,
        ["python", "-m", "alembic", "upgrade", "head"],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        logging.getLogger("alembic").error(f"Migration failed: {result.stderr}")

    # The multi-tenant reset migration drops all tenant tables and relies on
    # create_all to rebuild them from current ORM metadata.
    from app.database import Base
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # E2E hatch: allow disabling slowapi rate limiter when running Playwright,
    # which issues many login calls per minute across tests.
    import os
    if os.getenv("DISABLE_RATE_LIMIT") == "1":
        from app.api.routers.auth import limiter
        limiter.enabled = False
        logging.getLogger("app.startup").warning("Rate limiter DISABLED via DISABLE_RATE_LIMIT=1")

    # Surface insecure refresh-cookie config on every boot so a misconfigured
    # production deploy can't silently leak the refresh token over HTTP.
    from app.config import get_settings
    settings = get_settings()
    if not settings.refresh_cookie_secure:
        logging.getLogger("app.startup").warning(
            "REFRESH_COOKIE_SECURE=False — refresh token may be sent over HTTP. "
            "Acceptable in local dev; MUST be True in production."
        )

    # Bootstrap admin account
    async with async_session() as db:
        uow = SqlAlchemyUnitOfWork(db)
        await ensure_bootstrap_admin_exists(uow)

    # Start daily cron task
    cron_task = asyncio.create_task(_daily_cron_checks())

    yield

    # Cleanup
    cron_task.cancel()
    await engine.dispose()


app = FastAPI(
    title="Quản Lý Nhà Trọ API",
    description="API backend cho hệ thống quản lý nhà trọ",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
setup_cors(app)

# Rate limiting
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from app.api.routers.auth import limiter

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Static files for uploads
import os
os.makedirs("uploads", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# Exception handlers
app.add_exception_handler(AppException, app_exception_handler)


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    detail = normalize_http_exception_detail(exc.detail)
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "message": extract_user_message_from_detail(detail),
            "detail": detail,
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "message": "Dữ liệu không hợp lệ. Vui lòng kiểm tra lại.",
            "detail": exc.errors(),
        },
    )


from app.domain.exceptions import ConflictError, DomainError, NotFoundError


@app.exception_handler(ConflictError)
async def conflict_exception_handler(request: Request, exc: ConflictError):
    return JSONResponse(
        status_code=409,
        content={"success": False, "message": str(exc), "detail": str(exc)},
    )


@app.exception_handler(NotFoundError)
async def notfound_exception_handler(request: Request, exc: NotFoundError):
    return JSONResponse(
        status_code=404,
        content={"success": False, "message": str(exc), "detail": str(exc)},
    )


@app.exception_handler(DomainError)
async def domain_exception_handler(request: Request, exc: DomainError):
    return JSONResponse(
        status_code=400,
        content={"success": False, "message": str(exc), "detail": str(exc)},
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "message": "Đã xảy ra lỗi hệ thống. Vui lòng thử lại sau.",
            "error_code": "INTERNAL_ERROR",
        },
    )


# Register all routers under /api/v1
PREFIX = "/api/v1"
app.include_router(auth.router, prefix=PREFIX)
app.include_router(accounts.router, prefix=PREFIX)
app.include_router(rooms.router, prefix=PREFIX)
app.include_router(services.router, prefix=PREFIX)
app.include_router(customers.router, prefix=PREFIX)
app.include_router(contracts.router, prefix=PREFIX)
app.include_router(bills.router, prefix=PREFIX)
app.include_router(payments.router, prefix=PREFIX)
app.include_router(requests_router.router, prefix=PREFIX)
app.include_router(so_dien_nuoc.router, prefix=PREFIX)
app.include_router(dashboard.router, prefix=PREFIX)
app.include_router(config.router, prefix=PREFIX)
app.include_router(notifications.router, prefix=PREFIX)
app.include_router(tenant.router, prefix=PREFIX)
app.include_router(landlord_profile.router, prefix=PREFIX)
app.include_router(landlord_certificate.router, prefix=PREFIX)
app.include_router(logs.router, prefix=PREFIX)
app.include_router(iot.router, prefix=PREFIX)
app.include_router(public_payments.router, prefix=PREFIX)
app.include_router(residence.router, prefix=PREFIX)
app.include_router(tax.router, prefix=PREFIX)
app.include_router(onboarding.router, prefix=PREFIX)
app.include_router(admin.router, prefix=PREFIX)
app.include_router(cron.router, prefix=PREFIX)


@app.get("/")
async def root():
    return {"message": "Quản Lý Nhà Trọ API", "docs": "/docs", "version": "1.0.0"}


@app.get("/health")
def health():
    return {"status": "ok"}
