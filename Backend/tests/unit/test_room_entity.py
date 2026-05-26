"""Unit tests for Room domain entity status transitions."""

import pytest

from app.domain.entities.room import Room
from app.domain.exceptions import DomainError


class TestRoomStatus:
    def _make_room(self, status=Room.STATUS_EMPTY):
        return Room(room_id=1, room_number="101", price=3_000_000, status=status)

    def test_initial_available(self):
        r = self._make_room()
        assert r.is_available()

    def test_empty_to_rented(self):
        r = self._make_room(Room.STATUS_EMPTY)
        r.mark_rented()
        assert r.status == Room.STATUS_RENTED

    def test_empty_to_maintenance(self):
        r = self._make_room(Room.STATUS_EMPTY)
        r.mark_maintenance()
        assert r.status == Room.STATUS_MAINTENANCE

    def test_rented_to_empty(self):
        r = self._make_room(Room.STATUS_RENTED)
        r.mark_empty()
        assert r.status == Room.STATUS_EMPTY

    def test_rented_to_maintenance(self):
        r = self._make_room(Room.STATUS_RENTED)
        r.mark_maintenance()
        assert r.status == Room.STATUS_MAINTENANCE

    def test_maintenance_to_empty(self):
        r = self._make_room(Room.STATUS_MAINTENANCE)
        r.mark_empty()
        assert r.status == Room.STATUS_EMPTY

    def test_maintenance_to_rented_raises(self):
        r = self._make_room(Room.STATUS_MAINTENANCE)
        with pytest.raises(DomainError, match="Cannot transition"):
            r.mark_rented()

    def test_empty_to_empty_raises(self):
        r = self._make_room(Room.STATUS_EMPTY)
        with pytest.raises(DomainError):
            r.mark_empty()

    def test_rented_to_rented_raises(self):
        r = self._make_room(Room.STATUS_RENTED)
        with pytest.raises(DomainError):
            r.mark_rented()


def test_import_rented_factory_sets_status_and_source():
    room = Room.import_rented(
        room_number="P101",
        price=2_500_000,
        area=20.0,
        description=None,
        import_source="WIZARD",
    )
    assert room.status == Room.STATUS_RENTED
    assert room.import_source == "WIZARD"
    assert room.room_number == "P101"
    assert room.price == 2_500_000


def test_import_rented_rejects_unknown_source():
    import pytest
    from app.domain.exceptions import DomainError
    with pytest.raises(DomainError, match="import_source"):
        Room.import_rented(room_number="P101", price=1.0, area=None,
                           description=None, import_source="UNKNOWN")
