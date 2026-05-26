"""Unit tests for TenantScope VO and tenant_context helpers."""

from __future__ import annotations

import pytest

from app.domain.exceptions import DomainError
from app.domain.value_objects.tenant_scope import (
    ROLE_ADMIN,
    ROLE_LANDLORD,
    ROLE_TENANT,
    TenantScope,
)
from app.utils.tenant_context import (
    get_tenant_scope,
    require_tenant_scope,
    tenant_scope_ctx,
)


class TestTenantScopeVO:
    def test_landlord_scope_must_equal_actor(self):
        with pytest.raises(DomainError):
            TenantScope(actor_account_id=10, role=ROLE_LANDLORD, landlord_account_id=20)

    def test_admin_can_have_no_landlord_scope(self):
        scope = TenantScope(actor_account_id=1, role=ROLE_ADMIN, landlord_account_id=None)
        assert scope.is_admin
        assert not scope.has_landlord_scope

    def test_admin_impersonating_landlord(self):
        scope = TenantScope(
            actor_account_id=1,
            role=ROLE_ADMIN,
            landlord_account_id=42,
            is_impersonating=True,
            impersonate_session_id="sess_1",
        )
        assert scope.is_impersonating
        assert scope.landlord_account_id == 42
        assert scope.can_mutate_landlord_data()

    def test_admin_without_impersonating_cannot_mutate(self):
        scope = TenantScope(actor_account_id=1, role=ROLE_ADMIN, landlord_account_id=None)
        assert not scope.can_mutate_landlord_data()

    def test_only_admin_can_impersonate(self):
        with pytest.raises(DomainError):
            TenantScope(
                actor_account_id=10,
                role=ROLE_LANDLORD,
                landlord_account_id=10,
                is_impersonating=True,
            )

    def test_impersonating_requires_target_landlord(self):
        with pytest.raises(DomainError):
            TenantScope(
                actor_account_id=1,
                role=ROLE_ADMIN,
                landlord_account_id=None,
                is_impersonating=True,
            )

    def test_require_landlord_scope_raises_when_none(self):
        scope = TenantScope(actor_account_id=1, role=ROLE_ADMIN, landlord_account_id=None)
        with pytest.raises(DomainError):
            scope.require_landlord_scope()

    def test_require_landlord_scope_returns_id(self):
        scope = TenantScope(actor_account_id=10, role=ROLE_LANDLORD, landlord_account_id=10)
        assert scope.require_landlord_scope() == 10

    def test_immutable(self):
        scope = TenantScope(actor_account_id=1, role=ROLE_ADMIN, landlord_account_id=None)
        with pytest.raises(Exception):
            scope.actor_account_id = 99  # type: ignore[misc]


class TestTenantContext:
    def test_default_is_none(self):
        assert get_tenant_scope() is None

    def test_require_raises_when_unset(self):
        with pytest.raises(RuntimeError):
            require_tenant_scope()

    def test_context_manager_sets_and_resets(self):
        scope = TenantScope(actor_account_id=5, role=ROLE_LANDLORD, landlord_account_id=5)
        assert get_tenant_scope() is None
        with tenant_scope_ctx(scope):
            assert get_tenant_scope() == scope
            assert require_tenant_scope() == scope
        assert get_tenant_scope() is None

    def test_nested_context_restores_outer(self):
        outer = TenantScope(actor_account_id=1, role=ROLE_ADMIN, landlord_account_id=None)
        inner = TenantScope(
            actor_account_id=1,
            role=ROLE_ADMIN,
            landlord_account_id=42,
            is_impersonating=True,
            impersonate_session_id="s1",
        )
        with tenant_scope_ctx(outer):
            assert get_tenant_scope() == outer
            with tenant_scope_ctx(inner):
                assert get_tenant_scope() == inner
            assert get_tenant_scope() == outer
