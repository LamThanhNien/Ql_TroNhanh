"""Tenant-scoped SQLAlchemy repository — applies landlord_account_id filter.

DDD note: tenant scoping is a cross-cutting infrastructure concern, NOT a
domain rule. Domain repositories know nothing about tenants; their
implementations enforce the filter transparently by reading from
``TenantContext``.

Contract for subclasses:
- ``model_class`` must have a ``landlord_account_id`` column.
- ``_to_model(entity)`` must populate ``landlord_account_id`` (use
  ``_resolve_landlord_id_for_write()`` to grab it from the active scope).
"""

from __future__ import annotations

from typing import Any, TypeVar

from sqlalchemy import func, select
from sqlalchemy.sql import Select

from app.domain.exceptions import DomainError
from app.infrastructure.database.repositories.base import SqlAlchemyRepository
from app.utils.tenant_context import require_tenant_scope

T = TypeVar("T")


class TenantScopedSqlAlchemyRepository(SqlAlchemyRepository[T]):
    """Auto-filters every query by ``landlord_account_id`` from TenantContext.

    Admin without impersonation: queries return data across all landlords
    (read-only ops); writes are rejected via ``_resolve_landlord_id_for_write``.
    """

    def _apply_tenant_filter(self, stmt: Select) -> Select:
        scope = require_tenant_scope()
        if scope.landlord_account_id is None:
            if scope.is_admin:
                return stmt
            raise DomainError("No landlord scope on non-admin request")
        column = getattr(self.model_class, "landlord_account_id")
        return stmt.where(column == scope.landlord_account_id)

    def _apply_optional_tenant_filter(self, stmt: Select) -> Select:
        """Filter only when a scope is set — for public/unauthenticated endpoints.

        Use sparingly. Required for public payment pages, share-link viewing, etc.
        """
        from app.utils.tenant_context import get_tenant_scope

        scope = get_tenant_scope()
        if scope is None or scope.landlord_account_id is None:
            return stmt
        column = getattr(self.model_class, "landlord_account_id")
        return stmt.where(column == scope.landlord_account_id)

    def _resolve_landlord_id_for_write(self) -> int:
        scope = require_tenant_scope()
        if not scope.can_mutate_landlord_data():
            raise DomainError(
                "Admin cannot mutate landlord data without impersonating"
            )
        return scope.require_landlord_scope()

    async def get(self, id: int) -> T | None:
        stmt = select(self.model_class).where(
            getattr(self.model_class, self.pk_field) == id
        )
        stmt = self._apply_tenant_filter(stmt)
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
        stmt = self._apply_tenant_filter(stmt)
        count_stmt = self._apply_tenant_filter(count_stmt)

        if filters:
            for key, value in filters.items():
                if value is not None and hasattr(self.model_class, key):
                    col = getattr(self.model_class, key)
                    if isinstance(value, str) and key in ("search", "q"):
                        continue
                    stmt = stmt.where(col == value)
                    count_stmt = count_stmt.where(col == value)

        total_result = await self.session.execute(count_stmt)
        total = total_result.scalar() or 0

        offset = (page - 1) * page_size
        stmt = stmt.offset(offset).limit(page_size)
        result = await self.session.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()], total

    async def update(self, entity: T) -> T:
        pk_value = getattr(entity, self.pk_field)
        stmt = select(self.model_class).where(
            getattr(self.model_class, self.pk_field) == pk_value
        )
        stmt = self._apply_tenant_filter(stmt)
        result = await self.session.execute(stmt)
        model = result.scalars().first()
        if not model:
            raise ValueError(
                f"{self.model_class.__name__} with {self.pk_field}={pk_value} "
                f"not found (or not in current tenant scope)"
            )
        self._update_model(model, entity)
        await self.session.flush()
        await self.session.refresh(model)
        return self._to_entity(model)

    async def delete(self, id: int) -> bool:
        stmt = select(self.model_class).where(
            getattr(self.model_class, self.pk_field) == id
        )
        stmt = self._apply_tenant_filter(stmt)
        result = await self.session.execute(stmt)
        model = result.scalars().first()
        if not model:
            return False
        await self.session.delete(model)
        await self.session.flush()
        return True
