"""What can go wrong when talking to 42."""

from __future__ import annotations


class IntraUnavailableError(Exception):
    """42 can't be reached or refused a read."""


class IntraUserNotFound(Exception):
    """The requested login does not exist on the Intra."""


class IntraAuthRequired(Exception):
    """No usable 42 user token: the student must log in again."""


class IntraApiError(Exception):
    """42 rejected an action for a non-auth reason (e.g. event full)."""
