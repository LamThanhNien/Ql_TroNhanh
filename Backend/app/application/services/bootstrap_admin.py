"""Bootstrap helpers for creating the initial super admin account."""

from __future__ import annotations

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.account import Account
from app.utils.security import hash_password


async def ensure_bootstrap_admin_exists(uow: IUnitOfWork) -> bool:
    """Create the default super admin if no admin account exists.

    Returns True when a bootstrap admin was created, otherwise False.
    """
    existing = await uow.accounts.find_admin()
    if existing is not None:
        return False

    await uow.accounts.add(Account(
        account_id=None,
        username="admin",
        password=hash_password("admin"),
        full_name="Super Admin",
        role=0,
        must_change_password=1,
    ))
    await uow.commit()
    return True
