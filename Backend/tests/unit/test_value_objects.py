"""Unit tests for domain value objects."""

import pytest
from datetime import date

from app.domain.value_objects.money import Money
from app.domain.value_objects.date_range import DateRange
from app.domain.value_objects.utility_usage import UtilityUsage
from app.domain.value_objects.signature import SignatureData
from datetime import datetime


class TestMoney:
    def test_create(self):
        m = Money(100_000)
        assert m.amount == 100_000
        assert m.currency == "VND"

    def test_negative_raises(self):
        with pytest.raises(ValueError):
            Money(-1)

    def test_add(self):
        result = Money(100) + Money(200)
        assert result.amount == 300

    def test_sub(self):
        result = Money(300) - Money(100)
        assert result.amount == 200

    def test_mul(self):
        result = Money(100) * 3
        assert result.amount == 300

    def test_comparison(self):
        assert Money(200) >= Money(100)
        assert Money(200) > Money(100)
        assert Money(100) <= Money(200)

    def test_different_currency_raises(self):
        with pytest.raises(ValueError):
            Money(100, "VND") + Money(100, "USD")

    def test_format_vnd(self):
        assert "₫" in Money(1_500_000).format()

    def test_immutable(self):
        m = Money(100)
        with pytest.raises(AttributeError):
            m.amount = 200


class TestDateRange:
    def test_create(self):
        dr = DateRange(date(2024, 1, 1), date(2024, 12, 31))
        assert dr.days == 365

    def test_invalid_range_raises(self):
        with pytest.raises(ValueError):
            DateRange(date(2024, 12, 31), date(2024, 1, 1))

    def test_same_date_raises(self):
        with pytest.raises(ValueError):
            DateRange(date(2024, 1, 1), date(2024, 1, 1))

    def test_contains(self):
        dr = DateRange(date(2024, 1, 1), date(2024, 12, 31))
        assert dr.contains(date(2024, 6, 15))
        assert not dr.contains(date(2025, 1, 1))

    def test_overlaps(self):
        dr1 = DateRange(date(2024, 1, 1), date(2024, 6, 30))
        dr2 = DateRange(date(2024, 6, 1), date(2024, 12, 31))
        dr3 = DateRange(date(2024, 7, 1), date(2024, 12, 31))
        assert dr1.overlaps(dr2)
        assert not dr1.overlaps(dr3)

    def test_expired(self):
        dr = DateRange(date(2020, 1, 1), date(2020, 12, 31))
        assert dr.is_expired(as_of=date(2024, 1, 1))

    def test_months(self):
        dr = DateRange(date(2024, 1, 1), date(2024, 7, 1))
        assert dr.months == 6


class TestUtilityUsage:
    def test_consumption(self):
        u = UtilityUsage(100, 250)
        assert u.consumption == 150

    def test_cost(self):
        u = UtilityUsage(100, 250)
        assert u.cost(3500) == 150 * 3500

    def test_invalid_raises(self):
        with pytest.raises(ValueError):
            UtilityUsage(250, 100)

    def test_zero_consumption(self):
        u = UtilityUsage(100, 100)
        assert u.consumption == 0


class TestSignatureData:
    def test_create(self):
        sig = SignatureData(
            image_data="data:image/png;base64,abc123",
            signer_id=1,
            signer_ip="127.0.0.1",
            timestamp=datetime(2024, 1, 1),
        )
        assert sig.signer_id == 1

    def test_empty_image_raises(self):
        with pytest.raises(ValueError):
            SignatureData(
                image_data="",
                signer_id=1,
                signer_ip="127.0.0.1",
                timestamp=datetime(2024, 1, 1),
            )

    def test_oversized_image_raises(self):
        huge = "x" * (500 * 1024 * 2)
        with pytest.raises(ValueError):
            SignatureData(
                image_data=huge,
                signer_id=1,
                signer_ip="127.0.0.1",
                timestamp=datetime(2024, 1, 1),
            )
