"""
Pure unit tests for Backend/app/utils/vietqr.py — no database, no network calls.
"""

from app.utils.vietqr import resolve_bank_bin, build_vietqr_url, make_payment_content


# ---------------------------------------------------------------------------
# resolve_bank_bin
# ---------------------------------------------------------------------------

class TestResolveBankBin:
    def test_vcb_uppercase(self):
        assert resolve_bank_bin("VCB") == "970436"

    def test_vcb_lowercase(self):
        assert resolve_bank_bin("vcb") == "970436"

    def test_vcb_mixed_case(self):
        assert resolve_bank_bin("Vcb") == "970436"

    def test_techcombank(self):
        assert resolve_bank_bin("TCB") == "970407"

    def test_mbbank(self):
        assert resolve_bank_bin("MB") == "970422"

    def test_bidv(self):
        assert resolve_bank_bin("BIDV") == "970418"

    def test_vietinbank_alias(self):
        assert resolve_bank_bin("VTB") == "970415"
        assert resolve_bank_bin("CTG") == "970415"
        assert resolve_bank_bin("VIETINBANK") == "970415"

    def test_unknown_bank(self):
        assert resolve_bank_bin("UNKNOWN") is None

    def test_empty_string(self):
        assert resolve_bank_bin("") is None

    def test_random_code(self):
        assert resolve_bank_bin("XYZ123") is None


# ---------------------------------------------------------------------------
# build_vietqr_url
# ---------------------------------------------------------------------------

class TestBuildVietqrUrl:
    def test_valid_bank_returns_url(self):
        url = build_vietqr_url(
            bank_short_code="VCB",
            account_number="0123456789",
            account_name="NGUYEN VAN A",
            amount=3000000,
            add_info="PHONG 101 T03/2026",
        )
        assert url is not None
        assert "img.vietqr.io" in url
        assert "970436" in url  # VCB BIN
        assert "0123456789" in url
        assert "3000000" in url

    def test_url_contains_encoded_info(self):
        url = build_vietqr_url(
            bank_short_code="TCB",
            account_number="9876543210",
            account_name="TRAN THI B",
            amount=5000000,
            add_info="PHONG A01 T12/2026",
        )
        assert url is not None
        assert "970407" in url  # TCB BIN
        # add_info and account_name should be URL-encoded
        assert "PHONG" in url
        assert "amount=5000000" in url

    def test_invalid_bank_returns_none(self):
        url = build_vietqr_url(
            bank_short_code="UNKNOWN_BANK",
            account_number="0123456789",
            account_name="Test",
            amount=1000000,
            add_info="test",
        )
        assert url is None

    def test_url_uses_compact2_template_by_default(self):
        url = build_vietqr_url(
            bank_short_code="VCB",
            account_number="0123456789",
            account_name="Test",
            amount=1000,
            add_info="test",
        )
        assert url is not None
        assert "compact2" in url

    def test_url_custom_template(self):
        url = build_vietqr_url(
            bank_short_code="VCB",
            account_number="0123456789",
            account_name="Test",
            amount=1000,
            add_info="test",
            template="compact",
        )
        assert url is not None
        assert "compact.jpg" in url

    def test_url_format_structure(self):
        url = build_vietqr_url(
            bank_short_code="ACB",
            account_number="111222333",
            account_name="NAME",
            amount=2500000,
            add_info="INFO",
        )
        assert url is not None
        # Format: https://img.vietqr.io/image/{BIN}-{account}-{template}.jpg?...
        assert url.startswith("https://img.vietqr.io/image/970416-111222333-compact2.jpg")


# ---------------------------------------------------------------------------
# make_payment_content
# ---------------------------------------------------------------------------

class TestMakePaymentContent:
    def test_standard_format(self):
        result = make_payment_content("101", 3, 2026)
        assert result == "PHONG 101 T03/2026"

    def test_single_digit_month_padded(self):
        result = make_payment_content("A01", 1, 2026)
        assert result == "PHONG A01 T01/2026"

    def test_double_digit_month(self):
        result = make_payment_content("B02", 12, 2025)
        assert result == "PHONG B02 T12/2025"

    def test_room_with_special_chars(self):
        result = make_payment_content("P-101", 6, 2026)
        assert result == "PHONG P-101 T06/2026"

    def test_format_contains_room_number(self):
        result = make_payment_content("ROOM99", 9, 2026)
        assert "ROOM99" in result
        assert "PHONG" in result

    def test_format_contains_month_year(self):
        result = make_payment_content("X", 11, 2027)
        assert "T11/2027" in result
