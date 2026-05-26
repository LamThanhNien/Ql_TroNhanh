"""Request-scoped TenantScope holder.

The ContextVar lives in the utils layer because it is a cross-cutting concern
that bridges the API/middleware boundary to the application/infrastructure
layers. Repositories read it to auto-filter queries; commands read it to
enforce mutation rules. Set once per request from JWT claims.
"""

from __future__ import annotations

from contextvars import ContextVar, Token

from app.domain.value_objects.tenant_scope import TenantScope


_tenant_scope: ContextVar[TenantScope | None] = ContextVar(
    "tenant_scope", default=None
)


def get_tenant_scope() -> TenantScope | None:
    return _tenant_scope.get()


def require_tenant_scope() -> TenantScope:
    scope = _tenant_scope.get()
    if scope is None:
        raise RuntimeError("TenantScope is not set for this request")
    return scope


def set_tenant_scope(scope: TenantScope) -> Token:
    return _tenant_scope.set(scope)


def reset_tenant_scope(token: Token) -> None:
    _tenant_scope.reset(token)


class tenant_scope_ctx:
    """Context manager — for tests and background tasks."""

    def __init__(self, scope: TenantScope):
        self._scope = scope
        self._token: Token | None = None

    def __enter__(self) -> TenantScope:
        self._token = set_tenant_scope(self._scope)
        return self._scope

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        if self._token is not None:
            reset_tenant_scope(self._token)
