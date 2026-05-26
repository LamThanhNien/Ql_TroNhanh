import pytest
from unittest.mock import AsyncMock, MagicMock

from app.application.commands.onboarding.commit_session import (
    CommitOnboardingSessionCommand,
    CommitOnboardingSessionHandler,
)
from app.domain.entities.onboarding_session import OnboardingSession


def _with_id(obj, id_value, attr="room_id"):
    setattr(obj, attr, id_value)
    return obj


@pytest.mark.asyncio
async def test_commit_creates_rooms_customers_contracts_baselines_and_outstanding():
    uow = MagicMock()
    uow.commit = AsyncMock()
    uow.rooms = MagicMock()
    uow.rooms.find_by_number = AsyncMock(return_value=None)
    uow.rooms.add = AsyncMock(side_effect=lambda r: _with_id(r, 100))
    uow.customers = MagicMock()
    uow.customers.add = AsyncMock(side_effect=lambda c: _with_id(c, 200, "customer_id"))
    uow.accounts = MagicMock()
    uow.accounts.find_by_username = AsyncMock(return_value=None)
    uow.accounts.add = AsyncMock(side_effect=lambda a: _with_id(a, 300, "account_id"))
    uow.contracts = MagicMock()
    uow.contracts.add = AsyncMock(side_effect=lambda c: _with_id(c, 400, "contract_id"))
    uow.bills = MagicMock()
    uow.bills.add = AsyncMock(side_effect=lambda b: _with_id(b, 500, "bill_id"))
    uow.payments = MagicMock()
    uow.payments.add = AsyncMock(side_effect=lambda p: _with_id(p, 600, "payment_id"))
    uow.utility_readings = MagicMock()
    uow.utility_readings.add = AsyncMock(side_effect=lambda r: _with_id(r, 700, "id"))
    uow.onboarding_sessions = MagicMock()
    session = OnboardingSession(
        id=1, landlord_account_id=10, current_step=5,
        payload={
            "rooms": [{"room_number": "P101", "price": 2500000, "area": 20.0, "status": 1}],
            "tenants": [{"room_number": "P101", "full_name": "Nguyen Van A",
                         "phone": "0900000001", "cccd": "001"}],
            "contracts": [{"room_number": "P101", "import_mode": "LEGACY_PAPER",
                           "start_date": "2025-01-01", "end_date": "2026-12-31",
                           "deposit": 5000000, "legacy_paper_url": None}],
            "baselines": [{"room_number": "P101", "month": 5, "year": 2026,
                           "electric_start": 1200, "water_start": 50}],
            "outstanding": [{"room_number": "P101", "month": 4, "year": 2026,
                             "total_amount": 3500000,
                             "description": "Nợ tháng 4"}],
            "deposits": [{"room_number": "P101", "amount": 5000000,
                          "paid_at": "2025-01-15"}],
        },
        status="IN_PROGRESS",
    )
    uow.onboarding_sessions.get = AsyncMock(return_value=session)
    uow.onboarding_sessions.update = AsyncMock(side_effect=lambda s: s)

    handler = CommitOnboardingSessionHandler(uow)
    result = await handler.handle(CommitOnboardingSessionCommand(
        session_id=1, landlord_account_id=10,
    ))

    assert result.status == "COMMITTED"
    uow.rooms.add.assert_called_once()
    uow.accounts.add.assert_called_once()
    uow.customers.add.assert_called_once()
    uow.contracts.add.assert_called_once()
    uow.bills.add.assert_called_once()
    uow.payments.add.assert_called_once()
    uow.utility_readings.add.assert_called_once()
    uow.commit.assert_awaited()
