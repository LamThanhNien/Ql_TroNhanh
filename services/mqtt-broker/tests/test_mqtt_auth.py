import sys
import os
from unittest.mock import patch, MagicMock

# Use conftest pattern from tests/ for path handling — conftest already injects backend/
from services.mqtt_auth import authenticate


def test_authenticate_missing_returns_false():
    assert authenticate("", "") is False
    assert authenticate("u", None) is False


@patch("services.mqtt_auth.verify_password")
@patch("services.mqtt_auth.get_by_username")
@patch("services.mqtt_auth.session_scope")
def test_authenticate_valid(mock_scope, mock_get, mock_verify):
    session = MagicMock()
    mock_scope.return_value.__enter__.return_value = session
    mock_scope.return_value.__exit__.return_value = False
    cred = MagicMock(revoked_at=None, password_hash="hash")
    mock_get.return_value = cred
    mock_verify.return_value = True
    assert authenticate("u", "p") is True


@patch("services.mqtt_auth.get_by_username")
@patch("services.mqtt_auth.session_scope")
def test_authenticate_revoked(mock_scope, mock_get):
    session = MagicMock()
    mock_scope.return_value.__enter__.return_value = session
    mock_scope.return_value.__exit__.return_value = False
    cred = MagicMock(revoked_at="2026-04-18", password_hash="hash")
    mock_get.return_value = cred
    assert authenticate("u", "p") is False


@patch("services.mqtt_auth.get_by_username")
@patch("services.mqtt_auth.session_scope")
def test_authenticate_unknown_user(mock_scope, mock_get):
    session = MagicMock()
    mock_scope.return_value.__enter__.return_value = session
    mock_scope.return_value.__exit__.return_value = False
    mock_get.return_value = None
    assert authenticate("u", "p") is False
