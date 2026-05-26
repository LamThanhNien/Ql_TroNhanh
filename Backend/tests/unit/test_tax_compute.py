"""Unit tests for VN 2026 tax computation.

Legal sources cited per test:
- Luật thuế GTGT 48/2024/QH15 (hiệu lực 01/01/2026): ngưỡng doanh thu cho thuê
  ≤ 500 triệu/năm thuộc đối tượng không chịu thuế GTGT.
- Thông tư 40/2021/TT-BTC (hướng dẫn thuế cá nhân kinh doanh, sửa đổi 2025):
  thuế suất GTGT 5% / TNCN 5% áp dụng cho hoạt động cho thuê tài sản.

The two PIT-base interpretations supported by ``compute_tax(..., pit_basis=...)``:

- ``EXCESS`` — TNCN = 5% × (annual_revenue − 500tr).  *Reading 1*: chỉ phần
  vượt ngưỡng chịu thuế. (Cách diễn đạt theo bản tóm tắt 2026.)
- ``FULL``   — TNCN = 5% × annual_revenue (khi đã vượt ngưỡng).  *Reading 2*:
  cách tính phổ biến của cơ quan thuế Việt Nam cho hộ kinh doanh khoán
  (xem Phụ lục Thông tư 40/2021/TT-BTC).

Tests pin both interpretations explicitly so that an accidental switch in the
default basis in ``SystemConfig`` cannot silently change tax owed across the
fleet without a test failure.
"""

import pytest

from app.application.services.tax_report_service import (
    PIT_BASIS_EXCESS,
    PIT_BASIS_FULL,
    compute_tax,
    tax_profile_for_business_code,
)


THRESHOLD = 500_000_000
VAT_RATE = 0.05
PIT_RATE = 0.05


class TestComputeTaxEdges:
    def test_below_threshold_no_tax(self):
        vat, pit, above = compute_tax(
            period_revenue=400_000_000,
            annual_revenue=400_000_000,
            threshold=THRESHOLD, vat_rate=VAT_RATE, pit_rate=PIT_RATE,
        )
        assert vat == 0
        assert pit == 0
        assert above is False

    def test_exactly_threshold_no_tax(self):
        # Luật: chỉ tính khi "vượt" 500tr; bằng đúng ngưỡng → miễn.
        vat, pit, above = compute_tax(
            period_revenue=500_000_000,
            annual_revenue=500_000_000,
            threshold=THRESHOLD, vat_rate=VAT_RATE, pit_rate=PIT_RATE,
        )
        assert vat == 0
        assert pit == 0
        assert above is False

    def test_zero_revenue(self):
        vat, pit, above = compute_tax(
            period_revenue=0,
            annual_revenue=0,
            threshold=THRESHOLD, vat_rate=VAT_RATE, pit_rate=PIT_RATE,
        )
        assert vat == 0
        assert pit == 0
        assert above is False

    def test_invalid_pit_basis_raises(self):
        with pytest.raises(ValueError):
            compute_tax(
                period_revenue=900_000_000, annual_revenue=900_000_000,
                threshold=THRESHOLD, vat_rate=VAT_RATE, pit_rate=PIT_RATE,
                pit_basis="OTHER",
            )


class TestComputeTaxBasisExcess:
    """PIT computed on revenue *above* threshold only."""

    def test_900m_excess_basis(self):
        # Reading 1 — bản tóm tắt 2026: GTGT 45tr, TNCN 20tr (chỉ 400tr vượt × 5%).
        vat, pit, above = compute_tax(
            period_revenue=900_000_000,
            annual_revenue=900_000_000,
            threshold=THRESHOLD, vat_rate=VAT_RATE, pit_rate=PIT_RATE,
            pit_basis=PIT_BASIS_EXCESS,
        )
        assert above is True
        assert vat == 45_000_000
        assert pit == 20_000_000
        assert vat + pit == 65_000_000

    def test_just_above_threshold_excess(self):
        # 500,000,001 VND — vượt 1 VND → PIT chỉ tính 1 VND × 5%.
        vat, pit, above = compute_tax(
            period_revenue=500_000_001,
            annual_revenue=500_000_001,
            threshold=THRESHOLD, vat_rate=VAT_RATE, pit_rate=PIT_RATE,
            pit_basis=PIT_BASIS_EXCESS,
        )
        assert above is True
        assert vat == pytest.approx(500_000_001 * 0.05)
        assert pit == pytest.approx(1 * 0.05)

    def test_quarterly_prorate_excess(self):
        # Annual 900tr, quarter 300tr (1/3 năm) → PIT quarter = 20tr × 1/3.
        vat, pit, above = compute_tax(
            period_revenue=300_000_000,
            annual_revenue=900_000_000,
            threshold=THRESHOLD, vat_rate=VAT_RATE, pit_rate=PIT_RATE,
            pit_basis=PIT_BASIS_EXCESS,
        )
        assert above is True
        assert vat == 15_000_000  # 300tr × 5%
        assert pit == pytest.approx(20_000_000 * (300 / 900), rel=1e-6)

    def test_default_basis_is_excess(self):
        # Sanity: omitting pit_basis defaults to EXCESS — match historical behavior.
        vat_default, pit_default, _ = compute_tax(
            period_revenue=900_000_000, annual_revenue=900_000_000,
            threshold=THRESHOLD, vat_rate=VAT_RATE, pit_rate=PIT_RATE,
        )
        vat_excess, pit_excess, _ = compute_tax(
            period_revenue=900_000_000, annual_revenue=900_000_000,
            threshold=THRESHOLD, vat_rate=VAT_RATE, pit_rate=PIT_RATE,
            pit_basis=PIT_BASIS_EXCESS,
        )
        assert (vat_default, pit_default) == (vat_excess, pit_excess)


class TestComputeTaxBasisFull:
    """PIT computed on FULL revenue once threshold exceeded.

    This matches the practice for hộ kinh doanh khoán per Phụ lục Thông tư
    40/2021/TT-BTC (and the historical pre-2026 reading).
    """

    def test_900m_full_basis(self):
        # Reading 2: GTGT 45tr, TNCN 45tr (5% × 900tr) → tổng 90tr.
        vat, pit, above = compute_tax(
            period_revenue=900_000_000,
            annual_revenue=900_000_000,
            threshold=THRESHOLD, vat_rate=VAT_RATE, pit_rate=PIT_RATE,
            pit_basis=PIT_BASIS_FULL,
        )
        assert above is True
        assert vat == 45_000_000
        assert pit == 45_000_000
        assert vat + pit == 90_000_000

    def test_just_above_threshold_full(self):
        # 500,000,001 VND — toàn bộ doanh thu chịu PIT.
        vat, pit, above = compute_tax(
            period_revenue=500_000_001,
            annual_revenue=500_000_001,
            threshold=THRESHOLD, vat_rate=VAT_RATE, pit_rate=PIT_RATE,
            pit_basis=PIT_BASIS_FULL,
        )
        assert above is True
        assert vat == pytest.approx(500_000_001 * 0.05)
        assert pit == pytest.approx(500_000_001 * 0.05)

    def test_quarterly_prorate_full(self):
        vat, pit, above = compute_tax(
            period_revenue=300_000_000,
            annual_revenue=900_000_000,
            threshold=THRESHOLD, vat_rate=VAT_RATE, pit_rate=PIT_RATE,
            pit_basis=PIT_BASIS_FULL,
        )
        assert above is True
        assert vat == 15_000_000  # 300tr × 5%
        # PIT_annual = 45tr; PIT quarter = 45tr × (300/900) = 15tr.
        assert pit == pytest.approx(45_000_000 * (300 / 900), rel=1e-6)

    def test_below_threshold_full_basis_still_no_tax(self):
        # FULL basis kích hoạt chỉ khi vượt ngưỡng — dưới ngưỡng vẫn miễn.
        vat, pit, above = compute_tax(
            period_revenue=400_000_000, annual_revenue=400_000_000,
            threshold=THRESHOLD, vat_rate=VAT_RATE, pit_rate=PIT_RATE,
            pit_basis=PIT_BASIS_FULL,
        )
        assert vat == 0
        assert pit == 0
        assert above is False

class TestTaxBusinessCodeProfiles:
    def test_6810_uses_real_estate_declaration_forms_and_rates(self):
        profile = tax_profile_for_business_code("6810")

        assert profile.business_code == "6810"
        assert profile.primary_form == "01/BĐS"
        assert profile.appendix_forms == ("01/BK-BĐS",)
        assert profile.vat_rate == 0.05
        assert profile.pit_rate == 0.05

    @pytest.mark.parametrize("business_code", ["5520", "5590"])
    def test_lodging_codes_use_cnkd_declaration_and_lodging_rates(self, business_code):
        profile = tax_profile_for_business_code(business_code)

        assert profile.primary_form == "01/CNKD"
        assert profile.appendix_forms == ()
        assert profile.vat_rate == 0.05
        assert profile.pit_rate == 0.02

    def test_invalid_business_code_is_rejected(self):
        with pytest.raises(ValueError):
            tax_profile_for_business_code("9999")

    def test_55203_uses_boarding_house_profile(self):
        profile = tax_profile_for_business_code("55203")

        assert profile.business_code == "55203"
        assert profile.business_name.startswith("55203")
        assert profile.primary_form == "01/CNKD"
        assert profile.appendix_forms == ()
        assert profile.vat_rate == 0.05
        assert profile.pit_rate == 0.02

    def test_none_business_code_defaults_to_55203(self):
        profile = tax_profile_for_business_code(None)

        assert profile.business_code == "55203"
        assert profile.pit_rate == 0.02

    def test_empty_business_code_defaults_to_55203(self):
        profile = tax_profile_for_business_code("")

        assert profile.business_code == "55203"
