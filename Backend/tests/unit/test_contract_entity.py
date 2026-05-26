"""Unit tests for Contract domain entity lifecycle."""

import pytest
from datetime import date

from app.domain.entities.contract import Contract
from app.domain.exceptions import DomainError


class TestContractCreation:
    def test_create_valid(self):
        c = Contract(
            contract_id=None,
            customer_id=1,
            room_id=1,
            start_date=date(2024, 1, 1),
            end_date=date(2024, 12, 31),
            deposit=2_000_000,
        )
        assert c.status == Contract.STATUS_DRAFT

    def test_end_before_start_raises(self):
        with pytest.raises(DomainError, match="end_date must be after start_date"):
            Contract(
                contract_id=None,
                customer_id=1,
                room_id=1,
                start_date=date(2024, 12, 31),
                end_date=date(2024, 1, 1),
                deposit=0,
            )

    def test_same_dates_raises(self):
        with pytest.raises(DomainError):
            Contract(
                contract_id=None,
                customer_id=1,
                room_id=1,
                start_date=date(2024, 1, 1),
                end_date=date(2024, 1, 1),
                deposit=0,
            )


class TestContractSigning:
    def _make_contract(self, status=Contract.STATUS_DRAFT):
        c = Contract(
            contract_id=1,
            customer_id=1,
            room_id=1,
            start_date=date(2024, 1, 1),
            end_date=date(2024, 12, 31),
            deposit=2_000_000,
            status=status,
        )
        # Clear any events from creation
        c.events.clear()
        return c

    def test_landlord_sign_draft(self):
        c = self._make_contract(Contract.STATUS_DRAFT)
        c.landlord_sign()
        assert c.status == Contract.STATUS_LANDLORD_SIGNED

    def test_landlord_sign_non_draft_raises(self):
        c = self._make_contract(Contract.STATUS_ACTIVE)
        with pytest.raises(DomainError, match="Draft"):
            c.landlord_sign()

    def test_tenant_sign_after_landlord(self):
        c = self._make_contract(Contract.STATUS_LANDLORD_SIGNED)
        c.tenant_sign()
        assert c.status == Contract.STATUS_ACTIVE
        assert len(c.events) == 1  # ContractSigned event

    def test_tenant_sign_before_landlord_raises(self):
        c = self._make_contract(Contract.STATUS_DRAFT)
        with pytest.raises(DomainError, match="Landlord must sign"):
            c.tenant_sign()

    def test_signable_checks(self):
        c = self._make_contract(Contract.STATUS_DRAFT)
        assert c.is_signable_by_landlord()
        assert not c.is_signable_by_tenant()

        c.landlord_sign()
        assert not c.is_signable_by_landlord()
        assert c.is_signable_by_tenant()


class TestContractLifecycle:
    def _make_active(self):
        c = Contract(
            contract_id=1,
            customer_id=1,
            room_id=1,
            start_date=date(2024, 1, 1),
            end_date=date(2024, 12, 31),
            deposit=2_000_000,
            status=Contract.STATUS_ACTIVE,
        )
        c.events.clear()
        return c

    def test_terminate(self):
        c = self._make_active()
        c.terminate()
        assert c.status == Contract.STATUS_ENDED
        assert len(c.events) == 1

    def test_terminate_non_active_raises(self):
        c = self._make_active()
        c.terminate()
        with pytest.raises(DomainError, match="active"):
            c.terminate()

    def test_cancel_draft(self):
        c = Contract(
            contract_id=1, customer_id=1, room_id=1,
            start_date=date(2024, 1, 1), end_date=date(2024, 12, 31),
            deposit=0, status=Contract.STATUS_DRAFT,
        )
        c.events.clear()
        c.cancel()
        assert c.status == Contract.STATUS_CANCELLED

    def test_cancel_already_ended_raises(self):
        c = self._make_active()
        c.terminate()
        with pytest.raises(DomainError, match="already ended"):
            c.cancel()

    def test_renew(self):
        c = self._make_active()
        result = c.renew(date(2025, 12, 31), new_price=5_000_000)
        assert c.end_date == date(2025, 12, 31)
        assert result == 5_000_000
        assert len(c.events) == 1

    def test_renew_earlier_date_raises(self):
        c = self._make_active()
        with pytest.raises(DomainError, match="after current"):
            c.renew(date(2024, 6, 1))

    def test_renew_non_active_raises(self):
        c = Contract(
            contract_id=1, customer_id=1, room_id=1,
            start_date=date(2024, 1, 1), end_date=date(2024, 12, 31),
            deposit=0, status=Contract.STATUS_DRAFT,
        )
        with pytest.raises(DomainError, match="active"):
            c.renew(date(2025, 12, 31))

    def test_is_expired(self):
        c = self._make_active()
        assert c.is_expired(as_of=date(2025, 1, 1))
        assert not c.is_expired(as_of=date(2024, 6, 1))

    def test_days_until_expiry(self):
        c = self._make_active()
        assert c.days_until_expiry(as_of=date(2024, 12, 1)) == 30


from datetime import datetime


def test_import_legacy_skips_signing_flow():
    c = Contract.import_legacy(
        customer_id=1,
        room_id=1,
        start_date=date(2025, 1, 1),
        end_date=date(2026, 12, 31),
        deposit=5_000_000,
        legacy_paper_url="uploads/contracts/legacy/p101.pdf",
        note="Imported from paper contract",
    )
    assert c.status == Contract.STATUS_ACTIVE
    assert c.import_mode == "LEGACY_PAPER"
    assert c.content_hash is None
    assert c.legacy_paper_url == "uploads/contracts/legacy/p101.pdf"
    assert c.imported_at is not None
    assert isinstance(c.imported_at, datetime)


def test_import_legacy_rejects_landlord_sign_after_import():
    import pytest
    from app.domain.exceptions import DomainError
    c = Contract.import_legacy(
        customer_id=1, room_id=1,
        start_date=date(2025, 1, 1), end_date=date(2026, 12, 31),
        deposit=0,
    )
    with pytest.raises(DomainError, match="legacy"):
        c.landlord_sign()
