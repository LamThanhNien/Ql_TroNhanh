"""Base SQLAlchemy repository — generic CRUD with ORM↔domain entity mapping."""

from __future__ import annotations

from typing import Any, TypeVar

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.repositories.base import IRepository

T = TypeVar("T")  # Domain entity type
M = TypeVar("M")  # ORM model type


class SqlAlchemyRepository(IRepository[T]):
    """Base repo that maps between ORM models and domain entities.

    Subclasses must set:
        model_class: the SQLAlchemy ORM class
        pk_field: primary key column name (str)
    And implement:
        _to_entity(model) -> domain entity
        _to_model(entity) -> ORM model
    """

    model_class: type = None  # type: ignore
    pk_field: str = "id"

    def __init__(self, session: AsyncSession):
        self.session = session

    # ---- abstract mapping hooks (override in subclasses) ----

    def _to_entity(self, model) -> T:
        raise NotImplementedError

    def _to_model(self, entity: T):
        raise NotImplementedError

    def _update_model(self, model, entity: T):
        """Update existing ORM model from domain entity fields."""
        raise NotImplementedError

    # ---- IRepository implementation ----

    async def get(self, id: int) -> T | None:
        stmt = select(self.model_class).where(
            getattr(self.model_class, self.pk_field) == id
        )
        result = await self.session.execute(stmt)
        model = result.scalars().first()
        return self._to_entity(model) if model else None

    async def list(
        self,
        filters: dict[str, Any] | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[T], int]:
        stmt = select(self.model_class)
        count_stmt = select(func.count()).select_from(self.model_class)

        if filters:
            for key, value in filters.items():
                if value is not None and hasattr(self.model_class, key):
                    col = getattr(self.model_class, key)
                    if isinstance(value, str) and key in ("search", "q"):
                        continue  # handled by subclass
                    stmt = stmt.where(col == value)
                    count_stmt = count_stmt.where(col == value)

        total_result = await self.session.execute(count_stmt)
        total = total_result.scalar() or 0

        offset = (page - 1) * page_size
        stmt = stmt.offset(offset).limit(page_size)

        result = await self.session.execute(stmt)
        models = result.scalars().all()

        return [self._to_entity(m) for m in models], total

    async def add(self, entity: T) -> T:
        model = self._to_model(entity)
        self.session.add(model)
        await self.session.flush()
        await self.session.refresh(model)
        return self._to_entity(model)

    async def update(self, entity: T) -> T:
        pk_value = getattr(entity, self.pk_field)
        stmt = select(self.model_class).where(
            getattr(self.model_class, self.pk_field) == pk_value
        )
        result = await self.session.execute(stmt)
        model = result.scalars().first()
        if not model:
            raise ValueError(f"{self.model_class.__name__} with {self.pk_field}={pk_value} not found")
        self._update_model(model, entity)
        await self.session.flush()
        await self.session.refresh(model)
        return self._to_entity(model)

    async def delete(self, id: int) -> bool:
        stmt = select(self.model_class).where(
            getattr(self.model_class, self.pk_field) == id
        )
        result = await self.session.execute(stmt)
        model = result.scalars().first()
        if not model:
            return False
        await self.session.delete(model)
        await self.session.flush()
        return True
