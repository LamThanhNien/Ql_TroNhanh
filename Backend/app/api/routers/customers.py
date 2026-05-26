"""Customers router — thin layer delegating to command/query handlers."""

from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import AuditActor, get_audit_actor, get_current_user, get_uow, require_role
from app.application.commands.customers.create_customer import (
    AutoContractData, CreateCustomerCommand, CreateCustomerHandler,
)
from app.application.commands.customers.delete_customer import DeleteCustomerCommand, DeleteCustomerHandler
from app.application.commands.customers.update_customer import UpdateCustomerCommand, UpdateCustomerHandler
from app.application.queries.customers.get_customers import (
    GetCustomerHandler, GetCustomerQuery, GetCustomersHandler, GetCustomersQuery,
)
from app.application.queries.customers.get_customers_with_ct01 import (
    GetCustomersWithCt01Handler, GetCustomersWithCt01Query,
)
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.account import Account
from app.domain.exceptions import ConflictError, DomainError, NotFoundError
from app.schemas.common import APIResponse, PaginationMeta
from app.schemas.customer import CustomerCreate, CustomerUpdate
from app.utils.error_messages import exception_to_user_message

router = APIRouter(prefix="/customers", tags=["Customers"])


def _customer_dict(c):
    permanent_address = c.permanent_address or c.address
    return {
        "customer_id": c.customer_id, "full_name": c.full_name,
        "phone": c.phone, "email": c.email, "cccd": c.cccd,
        "date_of_birth": c.date_of_birth,
        "gender": c.gender,
        "place_of_origin": c.place_of_origin,
        "address": permanent_address,
        "permanent_address": permanent_address,
        "account_id": c.account_id,
        "created_date": str(c.created_date) if c.created_date else None,
    }


@router.get("")
async def list_customers(
    page: int = 1, page_size: int = 20, search: str | None = None,
    include: str | None = None,
    user: Account = Depends(require_role(0, 1)), uow: IUnitOfWork = Depends(get_uow),
):
    if include == "ct01":
        landlord_id = None if user.role == Account.ROLE_ADMIN else user.account_id
        enriched = await GetCustomersWithCt01Handler(uow).handle(GetCustomersWithCt01Query(
            page=page, page_size=page_size, search=search, landlord_account_id=landlord_id,
        ))
        total_pages = (enriched.total + page_size - 1) // page_size
        return APIResponse(
            data=[
                {
                    **_customer_dict(item.customer),
                    "ct01_state": {
                        "kind": item.ct01_state.kind,
                        "declaration_id": item.ct01_state.declaration_id,
                        "pdf_ready": item.ct01_state.pdf_ready,
                        "room_id": item.ct01_state.room_id,
                        "contract_id": item.ct01_state.contract_id,
                    },
                }
                for item in enriched.items
            ],
            pagination=PaginationMeta(page=page, page_size=page_size, total_items=enriched.total, total_pages=total_pages),
        )

    result = await GetCustomersHandler(uow).handle(GetCustomersQuery(
        page=page, page_size=page_size, search=search,
    ))
    total_pages = (result.total + page_size - 1) // page_size
    return APIResponse(
        data=[_customer_dict(c) for c in result.customers],
        pagination=PaginationMeta(page=page, page_size=page_size, total_items=result.total, total_pages=total_pages),
    )


@router.get("/{customer_id}")
async def get_customer(customer_id: int, user=Depends(require_role(0, 1)), uow: IUnitOfWork = Depends(get_uow)):
    try:
        customer = await GetCustomerHandler(uow).handle(GetCustomerQuery(customer_id=customer_id))
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Khách thuê không tồn tại")
    return APIResponse(data=_customer_dict(customer))


@router.post("")
async def create_customer(
    data: CustomerCreate, user=Depends(require_role(0, 1)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    auto_contract = None
    if data.auto_contract:
        auto_contract = AutoContractData(
            room_id=data.auto_contract.room_id,
            start_date=data.auto_contract.start_date,
            end_date=data.auto_contract.end_date,
            deposit=data.auto_contract.deposit,
        )

    try:
        result = await CreateCustomerHandler(uow).handle(CreateCustomerCommand(
            full_name=data.full_name, phone=data.phone, email=data.email,
            cccd=data.cccd, address=data.address,
            date_of_birth=data.date_of_birth,
            gender=data.gender,
            place_of_origin=data.place_of_origin,
            permanent_address=data.permanent_address,
            auto_contract=auto_contract,
            actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        ))
    except (ConflictError, DomainError, NotFoundError) as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))

    response_data = {
        "customer": _customer_dict(result.customer),
        "account": {
            "account_id": result.account_id,
            "username": result.username,
            "generated_password": result.generated_password,
            "default_password": result.generated_password,
        },
        "contract": {
            "contract_id": result.contract_id,
            "room_id": result.room_id,
            "room_number": result.room_number,
        } if result.contract_id else None,
    }
    return APIResponse(message="Tạo khách thuê thành công", data=response_data)


@router.put("/{customer_id}")
async def update_customer(
    customer_id: int, data: CustomerUpdate,
    user=Depends(require_role(0, 1)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        customer = await UpdateCustomerHandler(uow).handle(UpdateCustomerCommand(
            customer_id=customer_id, **data.model_dump(exclude_unset=True),
            actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        ))
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Khách thuê không tồn tại")
    return APIResponse(message="Cập nhật thành công", data=_customer_dict(customer))


@router.delete("/{customer_id}")
async def delete_customer(
    customer_id: int, user=Depends(require_role(0)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        await DeleteCustomerHandler(uow).handle(DeleteCustomerCommand(
            customer_id=customer_id,
            actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        ))
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Khách thuê không tồn tại")
    return APIResponse(message="Xóa khách thuê thành công")


@router.get("/{customer_id}/contracts")
async def get_customer_contracts(
    customer_id: int, user=Depends(require_role(0, 1)), uow: IUnitOfWork = Depends(get_uow),
):
    contracts = await uow.contracts.list_by_customer(customer_id)
    return APIResponse(data=[{
        "contract_id": c.contract_id, "room_id": c.room_id,
        "start_date": str(c.start_date), "end_date": str(c.end_date),
        "deposit": c.deposit, "status": c.status,
    } for c in contracts])


@router.get("/{customer_id}/bills")
async def get_customer_bills(
    customer_id: int, user=Depends(get_current_user), uow: IUnitOfWork = Depends(get_uow),
):
    if user.role == Account.ROLE_TENANT:
        try:
            customer = await GetCustomerHandler(uow).handle(GetCustomerQuery(customer_id=customer_id))
        except NotFoundError:
            raise HTTPException(status_code=404, detail="Khách thuê không tồn tại")
        if customer.account_id != user.account_id:
            raise HTTPException(status_code=403, detail="Không có quyền truy cập hóa đơn của khách thuê này")

    if user.role not in (Account.ROLE_ADMIN, Account.ROLE_LANDLORD, Account.ROLE_TENANT):
        raise HTTPException(status_code=403, detail="Không có quyền truy cập")

    all_bills = await uow.bills.list_by_customer(customer_id)
    return APIResponse(data=[{
        "bill_id": b.bill_id, "contract_id": b.contract_id,
        "month": b.month, "year": b.year,
        "total_amount": b.total_amount, "paid": b.paid,
    } for b in all_bills])
