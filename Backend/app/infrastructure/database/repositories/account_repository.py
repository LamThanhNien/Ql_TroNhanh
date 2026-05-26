"""SQLAlchemy implementation of IAccountRepository."""

from __future__ import annotations

from sqlalchemy import select

from app.domain.entities.account import Account as AccountEntity
from app.domain.repositories.account_repository import IAccountRepository
from app.infrastructure.database.models.account import Account
from app.infrastructure.database.repositories.base import SqlAlchemyRepository


class SqlAlchemyAccountRepository(SqlAlchemyRepository[AccountEntity], IAccountRepository):
    model_class = Account
    pk_field = "account_id"

    def _to_entity(self, model: Account) -> AccountEntity:
        return AccountEntity(
            account_id=model.account_id,
            username=model.username,
            password=model.password,
            full_name=model.full_name,
            role=model.role,
            status=model.status,
            phone=model.phone,
            email=model.email,
            cccd=model.cccd,
            must_change_password=model.must_change_password,
            iot_enabled=model.iot_enabled,
            created_date=model.created_date,
            updated_date=model.updated_date,
        )

    def _to_model(self, entity: AccountEntity) -> Account:
        return Account(
            username=entity.username,
            password=entity.password,
            full_name=entity.full_name,
            role=entity.role,
            status=entity.status,
            phone=entity.phone,
            email=entity.email,
            cccd=entity.cccd,
            must_change_password=entity.must_change_password,
            iot_enabled=entity.iot_enabled,
        )

    def _update_model(self, model: Account, entity: AccountEntity):
        model.full_name = entity.full_name
        model.phone = entity.phone
        model.email = entity.email
        model.cccd = entity.cccd
        model.role = entity.role
        model.status = entity.status
        model.must_change_password = entity.must_change_password
        model.iot_enabled = entity.iot_enabled
        if entity.password:
            model.password = entity.password

    async def find_by_username(self, username: str) -> AccountEntity | None:
        stmt = select(Account).where(Account.username == username)
        result = await self.session.execute(stmt)
        model = result.scalars().first()
        return self._to_entity(model) if model else None

    async def find_by_cccd(self, cccd: str) -> AccountEntity | None:
        stmt = select(Account).where(Account.cccd == cccd)
        result = await self.session.execute(stmt)
        model = result.scalars().first()
        return self._to_entity(model) if model else None

    async def find_admin(self) -> AccountEntity | None:
        stmt = select(Account).where(Account.role == 0).limit(1)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None

    async def list_by_role(
        self,
        role: int,
        *,
        search: str | None = None,
        status: int | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> tuple[list[AccountEntity], int]:
        from sqlalchemy import func
        stmt = select(Account).where(Account.role == role)
        count_stmt = select(func.count()).select_from(Account).where(Account.role == role)
        if status is not None:
            stmt = stmt.where(Account.status == status)
            count_stmt = count_stmt.where(Account.status == status)
        if search:
            pattern = f"%{search}%"
            stmt = stmt.where(
                Account.username.ilike(pattern) | Account.full_name.ilike(pattern)
            )
            count_stmt = count_stmt.where(
                Account.username.ilike(pattern) | Account.full_name.ilike(pattern)
            )
        total = (await self.session.execute(count_stmt)).scalar() or 0
        stmt = stmt.order_by(Account.account_id.desc()).offset((page - 1) * page_size).limit(page_size)
        rows = (await self.session.execute(stmt)).scalars().all()
        return [self._to_entity(r) for r in rows], int(total)
