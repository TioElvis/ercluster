"""Framework-free domain errors. Services raise them; HTTP mapping is elsewhere."""

from __future__ import annotations


class ServiceError(Exception):
    """Base class for domain-level failures."""


class NotFoundError(ServiceError):
    """The requested resource does not exist."""


class ForbiddenError(ServiceError):
    """The caller is authenticated but does not own the resource."""


class ConflictError(ServiceError):
    """The action conflicts with the current state (e.g. a full poll)."""


class ContentUnavailableError(ServiceError):
    """The upstream content source (GitHub) is missing or unreachable."""
