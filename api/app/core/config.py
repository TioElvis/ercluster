"""Application settings, read once from the environment (and ``api/.env``).

A field without a default is REQUIRED: if it is missing or empty the app does
not start and the error names every variable to fix. Values are never echoed
back, so secrets can't end up in logs.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from cryptography.fernet import Fernet
from pydantic import Field, ValidationError, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class ConfigError(RuntimeError):
    """The environment is incomplete or invalid."""


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,  # "X=" counts as unset
        extra="ignore",
    )

    # --- Required ---
    env: Literal["development", "production"]
    frontend_url: str

    forty_two_uid: str
    forty_two_secret: str
    forty_two_callback_url: str
    forty_two_campus_id: int

    jwt_secret: str
    token_encryption_key: str

    database_url: str
    direct_url: str

    github_repo: str
    github_branch: str
    github_write_token: str

    # --- Optional features ---
    vapid_public_key: str = ""
    vapid_private_key: str = ""
    vapid_subject: str = ""
    github_special_users: str = ""

    # --- Tuning ---
    port: int = 9000
    oauth_scope: str = "public profile"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24 * 7
    cookie_name: str = "access_token"
    cookie_secure: bool = False
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    cookie_domain: str | None = None
    # Proxies in front of the API that append to X-Forwarded-For. 0 = ignore it.
    trusted_proxy_hops: int = Field(default=1, ge=0, le=5)
    events_cache_ttl: int = 300
    github_cache_ttl: int = 300
    http_cache_seconds: int = 60
    max_upload_mb: int = Field(default=5, ge=1, le=50)
    notification_retention_days: int = Field(default=7, ge=1, le=365)
    stats_refresh_seconds: int = 10800
    stats_max_users: int = 300

    @field_validator("env", "cookie_samesite", mode="before")
    @classmethod
    def _lowercase(cls, v: object) -> object:
        return v.strip().lower() if isinstance(v, str) else v

    @field_validator("frontend_url")
    @classmethod
    def _origin(cls, v: str) -> str:
        return v.strip().rstrip("/")

    @field_validator("github_repo")
    @classmethod
    def _owner_and_name(cls, v: str) -> str:
        """Accept ``owner/name`` or a full GitHub URL; store ``owner/name``."""
        v = v.strip()
        for prefix in ("https://github.com/", "http://github.com/", "github.com/"):
            v = v.removeprefix(prefix)
        v = v.rstrip("/").removesuffix(".git")
        if v.count("/") != 1:
            raise ValueError("expected owner/name")
        return v

    @field_validator("token_encryption_key")
    @classmethod
    def _fernet_key(cls, v: str) -> str:
        try:
            Fernet(v.strip().encode())
        except (ValueError, TypeError):
            raise ValueError("not a valid Fernet key") from None
        return v.strip()

    @model_validator(mode="after")
    def _consistent(self) -> "Settings":
        vapid = (self.vapid_public_key, self.vapid_private_key, self.vapid_subject)
        if any(vapid):
            if not all(vapid):
                raise ValueError("set all three VAPID_* variables or none")
            if not self.vapid_subject.startswith(("mailto:", "https://")):
                raise ValueError("VAPID_SUBJECT must start with mailto: or https://")
        if self.is_production:
            if not self.cookie_secure:
                raise ValueError("COOKIE_SECURE must be true in production")
            if len(self.jwt_secret) < 32:
                raise ValueError("JWT_SECRET needs at least 32 characters in production")
        return self

    @property
    def is_production(self) -> bool:
        return self.env == "production"

    @property
    def cors_origins(self) -> list[str]:
        return [self.frontend_url]

    @property
    def push_configured(self) -> bool:
        return bool(self.vapid_public_key)

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def special_users(self) -> set[str]:
        return {x.strip().lower() for x in self.github_special_users.split(",") if x.strip()}

    def is_special_user(self, login: str) -> bool:
        return login.lower() in self.special_users


def _describe(error: ValidationError) -> str:
    """One line per problem, with variable names and never their values."""
    lines = []
    for item in error.errors(include_input=False, include_url=False):
        name = str(item["loc"][0]).upper() if item["loc"] else ""
        if item["type"] == "missing":
            lines.append(f"{name}: missing")
        else:
            message = item["msg"].removeprefix("Value error, ")
            lines.append(f"{name}: {message}" if name else message)
    return "\n  ".join(lines)


def load_settings(**overrides: object) -> Settings:
    try:
        return Settings(**overrides)  # type: ignore[arg-type]
    except ValidationError as exc:
        raise ConfigError(
            f"Invalid configuration (see api/.env.example):\n  {_describe(exc)}"
        ) from None


@lru_cache
def get_settings() -> Settings:
    """The process-wide settings."""
    return load_settings()
