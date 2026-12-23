"""Required variables, validation and the asyncpg URL sanitizer."""

from __future__ import annotations

import pytest

from app.core.config import ConfigError, load_settings
from app.core.db_url import asyncpg_url_and_connect_args
from tests.conftest import TEST_ENV


@pytest.mark.parametrize("name", sorted(TEST_ENV))
def test_each_required_variable_is_enforced(monkeypatch, name):
    monkeypatch.delenv(name)
    with pytest.raises(ConfigError, match=f"{name}: missing"):
        load_settings()


def test_empty_counts_as_missing_and_all_are_listed(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "")
    monkeypatch.setenv("DATABASE_URL", "")
    with pytest.raises(ConfigError) as error:
        load_settings()
    assert "JWT_SECRET: missing" in str(error.value)
    assert "DATABASE_URL: missing" in str(error.value)


def test_empty_optional_keeps_its_default(monkeypatch):
    monkeypatch.setenv("PORT", "")
    monkeypatch.setenv("FORTY_TWO_CAMPUS_ID", "30")
    settings = load_settings()
    assert (settings.port, settings.forty_two_campus_id) == (9000, 30)


def test_errors_never_echo_values(monkeypatch):
    monkeypatch.setenv("TOKEN_ENCRYPTION_KEY", "super-secret-but-invalid")
    with pytest.raises(ConfigError) as error:
        load_settings()
    assert "TOKEN_ENCRYPTION_KEY" in str(error.value)
    assert "super-secret" not in str(error.value)


@pytest.mark.parametrize(
    "override",
    [
        {"env": "production", "cookie_secure": False},
        {"env": "production", "cookie_secure": True, "jwt_secret": "short"},
        {"vapid_public_key": "only-one"},
        {"vapid_public_key": "a", "vapid_private_key": "b", "vapid_subject": "nope"},
        {"env": "staging"},
    ],
)
def test_inconsistent_settings_are_rejected(override):
    with pytest.raises(ConfigError):
        load_settings(**override)


def test_values_are_normalized():
    settings = load_settings(
        github_repo="https://github.com/owner/content.git/",
        frontend_url="http://localhost:3000/",
    )
    assert settings.github_repo == "owner/content"
    assert settings.cors_origins == ["http://localhost:3000"]


def test_strips_pgbouncer_and_disables_statement_cache():
    url, args = asyncpg_url_and_connect_args("postgresql://u:p@db.x.co:6543/postgres?pgbouncer=true")
    assert url == "postgresql+asyncpg://u:p@db.x.co:6543/postgres"
    assert args == {"statement_cache_size": 0}


def test_translates_sslmode():
    _, args = asyncpg_url_and_connect_args(
        "postgresql+asyncpg://u:p@h.pooler.x.com:6543/postgres?sslmode=require"
    )
    assert args == {"ssl": True, "statement_cache_size": 0}


def test_direct_and_sqlite_urls():
    assert asyncpg_url_and_connect_args("postgresql://u:p@db:5432/postgres") == (
        "postgresql+asyncpg://u:p@db:5432/postgres",
        {},
    )
    assert asyncpg_url_and_connect_args("sqlite+aiosqlite:///./x.db") == (
        "sqlite+aiosqlite:///./x.db",
        {},
    )
