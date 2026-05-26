import pytest
from app.domain.entities.onboarding_session import OnboardingSession
from app.domain.exceptions import DomainError


def test_new_session_starts_at_step_1():
    s = OnboardingSession.start(landlord_account_id=10)
    assert s.current_step == 1
    assert s.status == "IN_PROGRESS"
    assert s.payload == {}


def test_advance_one_step():
    s = OnboardingSession.start(landlord_account_id=10)
    s.advance_to(2, payload_patch={"rooms": [{"room_number": "P1"}]})
    assert s.current_step == 2
    assert s.payload["rooms"] == [{"room_number": "P1"}]


def test_cannot_skip_steps():
    s = OnboardingSession.start(landlord_account_id=10)
    with pytest.raises(DomainError, match="sequential"):
        s.advance_to(3, payload_patch={})


def test_commit_only_from_step_5():
    s = OnboardingSession.start(landlord_account_id=10)
    with pytest.raises(DomainError, match="step 5"):
        s.commit()
    for step in (2, 3, 4, 5):
        s.advance_to(step, payload_patch={})
    s.commit()
    assert s.status == "COMMITTED"


def test_cannot_advance_after_commit():
    s = OnboardingSession.start(landlord_account_id=10)
    for step in (2, 3, 4, 5):
        s.advance_to(step, payload_patch={})
    s.commit()
    with pytest.raises(DomainError, match="committed"):
        s.advance_to(5, payload_patch={})
