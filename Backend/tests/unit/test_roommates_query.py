"""Unit tests for get_my_roommates helpers: phone mask, year extract."""

from app.application.queries.tenant.get_my_roommates import _mask_phone, _extract_year


class TestMaskPhone:
    def test_none(self):
        assert _mask_phone(None) is None

    def test_empty(self):
        assert _mask_phone("") is None

    def test_short(self):
        assert _mask_phone("123") == "***"

    def test_standard(self):
        assert _mask_phone("0901234567") == "090***67"

    def test_with_spaces(self):
        assert _mask_phone("090 123 4567") == "090***67"

    def test_with_prefix(self):
        assert _mask_phone("+84901234567") == "849***67"


class TestExtractYear:
    def test_none(self):
        assert _extract_year(None) is None

    def test_iso(self):
        assert _extract_year("1995-06-15") == 1995

    def test_slash(self):
        assert _extract_year("15/06/1995") == 1995

    def test_year_only(self):
        assert _extract_year("1995") == 1995

    def test_invalid(self):
        assert _extract_year("abc") is None
