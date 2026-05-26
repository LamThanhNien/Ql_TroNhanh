"""SQLAlchemy implementation of IBillRepository."""

from __future__ import annotations

from datetime import date

from sqlalchemy import select, func as sa_func
from sqlalchemy.orm import selectinload

from sqlalchemy import func
from app.domain.entities.bill import Bill as BillEntity, BillDetail as BillDetailEntity
from app.domain.repositories.bill_repository import (
    BillDetailRow,
    BillRevenueRow,
    BillWithContext,
    IBillRepository,
    PublicBillSummary,
    PublicBillDetail,
)
from app.infrastructure.database.models.bill import Bill
from app.infrastructure.database.models.bill_detail import BillDetail
from app.infrastructure.database.models.contract import Contract as ContractModel
from app.infrastructure.database.models.customer import Customer as CustomerModel
from app.infrastructure.database.models.room import Room as RoomModel
from app.infrastructure.database.repositories.tenant_scoped_base import (
    TenantScopedSqlAlchemyRepository,
)


class SqlAlchemyBillRepository(
    TenantScopedSqlAlchemyRepository[BillEntity], IBillRepository
):
    model_class = Bill
    pk_field = "bill_id"

    async def get(self, id: int) -> BillEntity | None:
        stmt = select(Bill).options(selectinload(Bill.details)).where(Bill.bill_id == id)
        stmt = self._apply_tenant_filter(stmt)
        result = await self.session.execute(stmt)
        model = result.scalars().first()
        return self._to_entity(model) if model else None

    async def list(self, filters=None, page: int = 1, page_size: int = 20):
        stmt = select(Bill).options(selectinload(Bill.details))
        count_stmt = select(sa_func.count()).select_from(Bill)
        stmt = self._apply_tenant_filter(stmt)
        count_stmt = self._apply_tenant_filter(count_stmt)
        if filters:
            for key, value in filters.items():
                if value is not None and hasattr(Bill, key):
                    col = getattr(Bill, key)
                    if isinstance(value, str) and key in ("search", "q"):
                        continue
                    stmt = stmt.where(col == value)
                    count_stmt = count_stmt.where(col == value)
        total_result = await self.session.execute(count_stmt)
        total = total_result.scalar() or 0
        offset = (page - 1) * page_size
        stmt = stmt.offset(offset).limit(page_size)
        result = await self.session.execute(stmt)
        models = result.scalars().all()
        return [self._to_entity(m) for m in models], total

    async def add(self, entity: BillEntity) -> BillEntity:
        model = self._to_model(entity)
        self.session.add(model)
        await self.session.flush()
        await self.session.refresh(model, attribute_names=["bill_id", "created_date", "updated_date"])
        stmt = select(Bill).options(selectinload(Bill.details)).where(Bill.bill_id == model.bill_id)
        result = await self.session.execute(stmt)
        refreshed = result.scalars().first()
        return self._to_entity(refreshed)

    async def update(self, entity: BillEntity) -> BillEntity:
        stmt = select(Bill).options(selectinload(Bill.details)).where(Bill.bill_id == entity.bill_id)
        stmt = self._apply_tenant_filter(stmt)
        result = await self.session.execute(stmt)
        model = result.scalars().first()
        if not model:
            raise ValueError(f"Bill with bill_id={entity.bill_id} not found")
        self._update_model(model, entity)
        await self.session.flush()
        stmt2 = select(Bill).options(selectinload(Bill.details)).where(Bill.bill_id == model.bill_id)
        result2 = await self.session.execute(stmt2)
        refreshed = result2.scalars().first()
        return self._to_entity(refreshed)

    def _to_entity(self, model: Bill) -> BillEntity:
        details = []
        if hasattr(model, "details") and model.details:
            details = [
                BillDetailEntity(
                    detail_id=d.detail_id,
                    bill_id=d.bill_id,
                    type=d.type,
                    description=d.description,
                    quantity=d.quantity,
                    unit_price=d.unit_price,
                    amount=d.amount,
                )
                for d in model.details
            ]
        return BillEntity(
            bill_id=model.bill_id,
            landlord_account_id=model.landlord_account_id,
            contract_id=model.contract_id,
            month=model.month,
            year=model.year,
            total_amount=model.total_amount,
            subtotal_amount=model.subtotal_amount or 0.0,
            vat_amount=model.vat_amount or 0.0,
            due_date=model.due_date,
            paid=model.paid,
            signature_status=getattr(model, "signature_status", 0) or 0,
            invoice_no=getattr(model, "invoice_no", None),
            invoice_symbol=getattr(model, "invoice_symbol", None),
            xml_content=getattr(model, "xml_content", None),
            xml_hash=getattr(model, "xml_hash", None),
            signed_at=getattr(model, "signed_at", None),
            signer_id=getattr(model, "signer_id", None),
            signer_cert_serial=getattr(model, "signer_cert_serial", None),
            version=getattr(model, "version", 1) or 1,
            created_date=model.created_date,
            updated_date=model.updated_date,
            details=details,
        )

    def _to_model(self, entity: BillEntity) -> Bill:
        bill = Bill(
            landlord_account_id=entity.landlord_account_id or self._resolve_landlord_id_for_write(),
            contract_id=entity.contract_id,
            month=entity.month,
            year=entity.year,
            total_amount=entity.total_amount,
            subtotal_amount=entity.subtotal_amount or 0.0,
            vat_amount=entity.vat_amount or 0.0,
            due_date=entity.due_date,
            paid=entity.paid,
            signature_status=entity.signature_status or 0,
            invoice_no=entity.invoice_no,
            invoice_symbol=entity.invoice_symbol,
            xml_content=entity.xml_content,
            xml_hash=entity.xml_hash,
            signed_at=entity.signed_at,
            signer_id=entity.signer_id,
            signer_cert_serial=entity.signer_cert_serial,
            version=entity.version or 1,
        )
        for d in entity.details:
            bill.details.append(BillDetail(
                type=d.type,
                description=d.description,
                quantity=d.quantity,
                unit_price=d.unit_price,
                amount=d.amount,
            ))
        return bill

    def _update_model(self, model: Bill, entity: BillEntity):
        model.month = entity.month
        model.year = entity.year
        model.total_amount = entity.total_amount
        model.subtotal_amount = entity.subtotal_amount or 0.0
        model.vat_amount = entity.vat_amount or 0.0
        model.due_date = entity.due_date
        model.paid = entity.paid
        model.signature_status = entity.signature_status or 0
        model.invoice_no = entity.invoice_no
        model.invoice_symbol = entity.invoice_symbol
        model.xml_content = entity.xml_content
        model.xml_hash = entity.xml_hash
        model.signed_at = entity.signed_at
        model.signer_id = entity.signer_id
        model.signer_cert_serial = entity.signer_cert_serial
        model.version = entity.version or 1

    async def find_unpaid(self, page: int = 1, page_size: int = 20) -> tuple[list[BillEntity], int]:
        return await self.list(filters={"paid": 0}, page=page, page_size=page_size)

    async def find_by_contract_month(self, contract_id: int, month: int, year: int) -> BillEntity | None:
        stmt = select(Bill).options(selectinload(Bill.details)).where(
            Bill.contract_id == contract_id,
            Bill.month == month,
            Bill.year == year,
        )
        stmt = self._apply_tenant_filter(stmt)
        result = await self.session.execute(stmt)
        model = result.scalars().first()
        return self._to_entity(model) if model else None

    async def find_overdue(self) -> list[BillEntity]:
        stmt = select(Bill).options(selectinload(Bill.details)).where(
            Bill.paid == 0,
            Bill.due_date < date.today(),
        )
        stmt = self._apply_tenant_filter(stmt)
        result = await self.session.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    async def sum_unpaid(self) -> tuple[int, float]:
        stmt = select(
            sa_func.count(Bill.bill_id),
            sa_func.coalesce(sa_func.sum(Bill.total_amount), 0),
        ).where(Bill.paid == 0)
        stmt = self._apply_tenant_filter(stmt)
        result = await self.session.execute(stmt)
        row = result.one()
        return int(row[0]), float(row[1])

    async def monthly_totals(self, year: int, month: int) -> tuple[float, float]:
        total_stmt = select(
            sa_func.coalesce(sa_func.sum(Bill.total_amount), 0),
        ).where(Bill.year == year, Bill.month == month)
        paid_stmt = select(
            sa_func.coalesce(sa_func.sum(Bill.total_amount), 0),
        ).where(Bill.year == year, Bill.month == month, Bill.paid == 1)
        total_stmt = self._apply_tenant_filter(total_stmt)
        paid_stmt = self._apply_tenant_filter(paid_stmt)
        total = float((await self.session.execute(total_stmt)).scalar() or 0)
        paid = float((await self.session.execute(paid_stmt)).scalar() or 0)
        return total, paid

    async def get_for_customer(self, bill_id: int, customer_id: int) -> BillEntity | None:
        from app.infrastructure.database.models.contract import Contract as ContractModel
        stmt = (
            select(Bill)
            .options(selectinload(Bill.details))
            .join(ContractModel, Bill.contract_id == ContractModel.contract_id)
            .where(Bill.bill_id == bill_id, ContractModel.customer_id == customer_id)
        )
        stmt = self._apply_tenant_filter(stmt)
        m = (await self.session.execute(stmt)).scalar_one_or_none()
        return self._to_entity(m) if m else None

    async def find_unpaid_by_contract_month(self, contract_id: int, month: int, year: int) -> BillEntity | None:
        stmt = select(Bill).options(selectinload(Bill.details)).where(
            Bill.contract_id == contract_id,
            Bill.month == month,
            Bill.year == year,
            Bill.paid == 0,
        )
        stmt = self._apply_tenant_filter(stmt)
        m = (await self.session.execute(stmt)).scalar_one_or_none()
        return self._to_entity(m) if m else None

    @staticmethod
    def _normalized_phone_expr(column):
        normalized = func.coalesce(column, "")
        for token in (" ", ".", "-", "(", ")", "+"):
            normalized = func.replace(normalized, token, "")
        return normalized

    async def search_unpaid_by_phones(self, phone_candidates: list[str]) -> list[PublicBillSummary]:
        stmt = (
            select(Bill, ContractModel, CustomerModel, RoomModel)
            .join(ContractModel, Bill.contract_id == ContractModel.contract_id)
            .join(CustomerModel, ContractModel.customer_id == CustomerModel.customer_id)
            .join(RoomModel, ContractModel.room_id == RoomModel.room_id)
            .where(
                Bill.paid == 0,
                self._normalized_phone_expr(CustomerModel.phone).in_(phone_candidates),
            )
            .order_by(Bill.year.desc(), Bill.month.desc(), RoomModel.room_number.asc())
        )
        stmt = self._apply_optional_tenant_filter(stmt)
        rows = (await self.session.execute(stmt)).all()
        return [
            PublicBillSummary(
                bill_id=b.bill_id,
                contract_id=b.contract_id,
                month=b.month,
                year=b.year,
                total_amount=float(b.total_amount),
                due_date=b.due_date,
                paid=int(b.paid),
                customer_id=c.customer_id,
                customer_name=c.full_name,
                room_id=r.room_id,
                room_number=r.room_number,
                contract_status=ct.status,
            )
            for b, ct, c, r in rows
        ]

    async def get_with_details_by_phones(
        self, bill_id: int, phone_candidates: list[str]
    ) -> PublicBillDetail | None:
        stmt = (
            select(Bill)
            .join(ContractModel, Bill.contract_id == ContractModel.contract_id)
            .join(CustomerModel, ContractModel.customer_id == CustomerModel.customer_id)
            .options(
                selectinload(Bill.details),
                selectinload(Bill.payments),
                selectinload(Bill.contract).selectinload(ContractModel.room),
                selectinload(Bill.contract).selectinload(ContractModel.customer),
            )
            .where(
                Bill.bill_id == bill_id,
                self._normalized_phone_expr(CustomerModel.phone).in_(phone_candidates),
            )
        )
        stmt = self._apply_optional_tenant_filter(stmt)
        m = (await self.session.execute(stmt)).scalar_one_or_none()
        if not m:
            return None
        contract = m.contract
        customer = contract.customer if contract else None
        room = contract.room if contract else None
        return PublicBillDetail(
            bill_id=m.bill_id,
            contract_id=m.contract_id,
            month=m.month,
            year=m.year,
            total_amount=float(m.total_amount),
            due_date=m.due_date,
            paid=int(m.paid),
            customer_id=customer.customer_id if customer else None,
            customer_name=customer.full_name if customer else None,
            customer_phone=customer.phone if customer else None,
            room_id=room.room_id if room else None,
            room_number=room.room_number if room else None,
            details=[
                {
                    "detail_id": d.detail_id,
                    "type": d.type,
                    "description": d.description,
                    "quantity": d.quantity,
                    "unit_price": d.unit_price,
                    "amount": d.amount,
                }
                for d in (m.details or [])
            ],
            payments=[
                {
                    "payment_id": p.payment_id,
                    "amount_paid": p.amount_paid,
                    "payment_method": p.payment_method,
                    "status": p.status,
                    "created_date": str(p.created_date) if p.created_date else None,
                }
                for p in (m.payments or [])
            ],
        )

    async def list_for_bulk_export(
        self,
        *,
        year: int,
        months: tuple[int, ...] | None = None,
    ) -> list[BillWithContext]:
        stmt = (
            select(Bill, ContractModel, CustomerModel, RoomModel)
            .join(ContractModel, Bill.contract_id == ContractModel.contract_id)
            .outerjoin(CustomerModel, ContractModel.customer_id == CustomerModel.customer_id)
            .outerjoin(RoomModel, ContractModel.room_id == RoomModel.room_id)
            .options(selectinload(Bill.details))
            .where(Bill.year == year)
            .order_by(Bill.year, Bill.month, Bill.bill_id)
        )
        if months is not None:
            stmt = stmt.where(Bill.month.in_(months))
        stmt = self._apply_tenant_filter(stmt)
        rows = (await self.session.execute(stmt)).all()
        out: list[BillWithContext] = []
        for b, ct, cu, rm in rows:
            out.append(BillWithContext(
                bill_id=b.bill_id,
                contract_id=b.contract_id,
                month=int(b.month),
                year=int(b.year),
                total_amount=float(b.total_amount),
                paid=int(b.paid),
                created_date=b.created_date,
                due_date=b.due_date,
                contract_label=f"HĐ #{ct.contract_id}" if ct else None,
                customer_name=(cu.full_name if cu else None),
                room_number=(rm.room_number if rm else None),
                details=[
                    BillDetailRow(
                        detail_id=d.detail_id,
                        type=d.type,
                        description=d.description,
                        quantity=d.quantity,
                        unit_price=d.unit_price,
                        amount=d.amount,
                    )
                    for d in (b.details or [])
                ],
            ))
        return out

    async def list_for_year_export(self, year: int, month: int | None = None) -> list:
        stmt = (
            select(Bill)
            .options(selectinload(Bill.details))
            .where(Bill.year == year)
            .order_by(Bill.month, Bill.bill_id)
        )
        if month is not None:
            stmt = stmt.where(Bill.month == month)
        stmt = self._apply_tenant_filter(stmt)
        rows = (await self.session.execute(stmt)).scalars().all()
        return [self._to_entity(m) for m in rows]

    async def list_revenue_rows(
        self,
        *,
        year: int,
        months: tuple[int, ...] | None = None,
    ) -> list[BillRevenueRow]:
        stmt = (
            select(Bill, ContractModel, RoomModel)
            .join(ContractModel, Bill.contract_id == ContractModel.contract_id)
            .join(RoomModel, ContractModel.room_id == RoomModel.room_id)
            .where(Bill.year == year)
        )
        if months is not None:
            stmt = stmt.where(Bill.month.in_(months))
        stmt = self._apply_tenant_filter(stmt)
        rows = (await self.session.execute(stmt)).all()
        out: list[BillRevenueRow] = []
        for b, c, r in rows:
            out.append(BillRevenueRow(
                bill_id=b.bill_id,
                contract_id=c.contract_id,
                customer_id=c.customer_id,
                room_id=r.room_id,
                room_number=r.room_number,
                subtotal_amount=float(b.subtotal_amount or 0),
                vat_amount=float(b.vat_amount or 0),
                total_amount=float(b.total_amount),
                paid=int(b.paid),
                year=int(b.year),
                month=int(b.month),
            ))
        return out

    async def list_by_customer(self, customer_id: int) -> list[BillEntity]:
        stmt = (
            select(Bill)
            .options(selectinload(Bill.details))
            .join(ContractModel, Bill.contract_id == ContractModel.contract_id)
            .where(ContractModel.customer_id == customer_id)
            .order_by(Bill.bill_id.desc())
        )
        stmt = self._apply_tenant_filter(stmt)
        rows = (await self.session.execute(stmt)).scalars().all()
        return [self._to_entity(m) for m in rows]

    async def list_by_contract(self, contract_id: int) -> list[BillEntity]:
        stmt = (
            select(Bill)
            .options(selectinload(Bill.details))
            .where(Bill.contract_id == contract_id)
            .order_by(Bill.year.desc(), Bill.month.desc(), Bill.bill_id.desc())
        )
        stmt = self._apply_tenant_filter(stmt)
        rows = (await self.session.execute(stmt)).scalars().all()
        return [self._to_entity(m) for m in rows]

    async def next_invoice_no(self, invoice_symbol: str, year: int) -> str:
        stmt = select(sa_func.count(Bill.bill_id)).where(
            Bill.invoice_symbol == invoice_symbol,
            Bill.year == year,
            Bill.signature_status == 1,  # SIGNED
        )
        stmt = self._apply_tenant_filter(stmt)
        count = int((await self.session.execute(stmt)).scalar() or 0)
        return f"{count + 1:08d}"
