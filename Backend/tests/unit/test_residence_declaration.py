"""Unit tests for ResidenceDeclaration domain entity."""

import pytest

from app.domain.entities.residence_declaration import (
    ResidenceDeclaration,
    ResidenceOccupant,
)
from app.domain.exceptions import DomainError


def _make_decl(status=ResidenceDeclaration.STATUS_DRAFT, occupants=None):
    return ResidenceDeclaration(
        declaration_id=1,
        room_id=1,
        contract_id=None,
        landlord_account_id=1,
        status=status,
        occupants=occupants or [],
    )


class TestResidenceDeclaration:
    def test_draft_can_finalize_with_occupants(self):
        d = _make_decl(occupants=[ResidenceOccupant(
            occupant_id=1, declaration_id=1, customer_id=10,
        )])
        assert d.can_finalize(min_occupants=1) is True

    def test_draft_cannot_finalize_empty(self):
        d = _make_decl(occupants=[])
        assert d.can_finalize(min_occupants=1) is False

    def test_submitted_cannot_finalize_again(self):
        d = _make_decl(status=ResidenceDeclaration.STATUS_SUBMITTED, occupants=[
            ResidenceOccupant(occupant_id=1, declaration_id=1, customer_id=10),
        ])
        assert d.can_finalize() is False

    def test_finalize_transitions_to_submitted(self):
        d = _make_decl(occupants=[ResidenceOccupant(
            occupant_id=1, declaration_id=1, customer_id=10,
        )])
        d.finalize(pdf_path="/uploads/ct01/x.pdf")
        assert d.status == ResidenceDeclaration.STATUS_SUBMITTED
        assert d.ct01_pdf_path == "/uploads/ct01/x.pdf"
        assert d.submitted_at is not None

    def test_finalize_raises_if_insufficient(self):
        d = _make_decl(occupants=[])
        with pytest.raises(DomainError):
            d.finalize(pdf_path="/x.pdf", min_occupants=1)

    def test_mark_confirmed_requires_submitted(self):
        d = _make_decl(status=ResidenceDeclaration.STATUS_DRAFT)
        with pytest.raises(DomainError):
            d.mark_confirmed()

    def test_occupant_confirm_registered_sets_timestamp(self):
        occ = ResidenceOccupant(
            occupant_id=1, declaration_id=1, customer_id=10,
        )
        assert occ.already_registered_elsewhere is False
        occ.confirm_registered(note="Đã đăng ký tại phường X")
        assert occ.already_registered_elsewhere is True
        assert occ.registration_confirmed_at is not None
        assert occ.confirmation_note == "Đã đăng ký tại phường X"
