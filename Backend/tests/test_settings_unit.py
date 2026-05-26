import pytest
from app.config import Settings


def _clear_env(monkeypatch, names):
    for n in names:
        monkeypatch.delenv(n, raising=False)


def test_missing_database_url_raises(monkeypatch):
    _clear_env(monkeypatch, ["DATABASE_URL"])
    monkeypatch.setenv("SECRET_KEY", "x" * 40)
    with pytest.raises(Exception):
        Settings(_env_file=None)


def test_valid_env_loads(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@h/d")
    monkeypatch.setenv("SECRET_KEY", "x" * 40)
    s = Settings(_env_file=None)
    assert s.database_url.startswith("postgresql+asyncpg://")
