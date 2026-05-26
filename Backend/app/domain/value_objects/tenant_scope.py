"""TenantScope value object — defines the data isolation boundary for a request.

Captures *who* is acting (actor) and *which landlord's data* the request is scoped to.
The two diverge only when an admin impersonates a landlord.

Rules:
- Role 0 (Admin): landlord_account_id may be None (cross-landlord read) or set (impersonating).
- Role 1 (Landlord): landlord_account_id MUST equal actor_account_id.
- Role 2 (Tenant): landlord_account_id is resolved from the customer's landlord at login.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.exceptions import DomainError


ROLE_ADMIN = 0
ROLE_LANDLORD = 1
ROLE_TENANT = 2


@dataclass(frozen=True)
class TenantScope:
    actor_account_id: int
    role: int
    landlord_account_id: int | None
    is_impersonating: bool = False
    impersonate_session_id: str | None = None

    def __post_init__(self):
        if self.role not in (ROLE_ADMIN, ROLE_LANDLORD, ROLE_TENANT):
            raise DomainError(f"Unknown role: {self.role}")
        if self.role == ROLE_LANDLORD and self.landlord_account_id != self.actor_account_id:
            raise DomainError("Landlord scope must equal actor account")
        if self.role != ROLE_ADMIN and self.is_impersonating:
            raise DomainError("Only admin can impersonate")
        if self.is_impersonating and self.landlord_account_id is None:
            raise DomainError("Impersonating scope must have a target landlord")

    @property
    def is_admin(self) -> bool:
        return self.role == ROLE_ADMIN

    @property
    def is_landlord(self) -> bool:
        return self.role == ROLE_LANDLORD

    @property
    def is_tenant(self) -> bool:
        return self.role == ROLE_TENANT

    @property
    def has_landlord_scope(self) -> bool:
        return self.landlord_account_id is not None

    def require_landlord_scope(self) -> int:
        if self.landlord_account_id is None:
            raise DomainError("Operation requires landlord scope")
        return self.landlord_account_id

    def can_mutate_landlord_data(self) -> bool:
        if self.is_landlord or self.is_tenant:
            return True
        if self.is_admin and self.is_impersonating:
            return True
        return False
