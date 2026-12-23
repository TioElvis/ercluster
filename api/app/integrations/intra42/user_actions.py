"""Event sign-up with the student's own token (42 refuses the app token)."""

from __future__ import annotations

import logging

from intra42 import AsyncClient
from intra42.exceptions import (
    AuthenticationError,
    FortyTwoAPIError,
    NotFoundError,
    PermissionDeniedError,
    ValidationError,
)

from .client import HTTP_TIMEOUT, LOGIN_RE
from .errors import IntraApiError, IntraAuthRequired

logger = logging.getLogger("app.intra.user_actions")


def _user_client(access_token: str) -> AsyncClient:
    return AsyncClient.from_access_token(access_token, timeout=HTTP_TIMEOUT)


async def subscribe(access_token: str, login: str, event_id: int) -> int:
    """Sign the student up; return the 42 ``events_user`` id."""
    async with _user_client(access_token) as client:
        try:
            registration = await client.events_users.subscribe(
                event_id=event_id, user_id=await _own_id(client)
            )
            return int(registration.id)
        except (AuthenticationError, PermissionDeniedError) as exc:
            raise IntraAuthRequired("42 rejected the token") from exc
        except ValidationError as exc:
            # Usually "already registered": recover the existing id.
            existing = await _find_registration(client, login, event_id)
            if existing is not None:
                return existing
            raise IntraApiError("Iscrizione rifiutata da 42 (evento pieno o già iscritto)") from exc
        except FortyTwoAPIError as exc:
            logger.warning("42 sign-up failed: %s", exc)
            raise IntraApiError("42 non ha accettato l'iscrizione") from exc


async def unsubscribe(access_token: str, events_user_id: int) -> None:
    async with _user_client(access_token) as client:
        try:
            await client.events_users.unsubscribe(events_user_id)
        except NotFoundError:
            return  # already gone on 42
        except (AuthenticationError, PermissionDeniedError) as exc:
            raise IntraAuthRequired("42 rejected the token") from exc
        except FortyTwoAPIError as exc:
            logger.warning("42 cancellation failed: %s", exc)
            raise IntraApiError("42 non ha accettato la cancellazione") from exc


async def _own_id(client: AsyncClient) -> int:
    """The numeric 42 id of the token owner; read per call, never stored."""
    data = (await client.request("GET", "/me")).json()
    intra_id = data.get("id") if isinstance(data, dict) else None
    if not isinstance(intra_id, int):
        raise IntraApiError("42 non ha risposto con il profilo")
    return intra_id


async def _find_registration(client: AsyncClient, login: str, event_id: int) -> int | None:
    if not LOGIN_RE.fullmatch(login):
        return None
    try:
        response = await client.request(
            "GET", f"/users/{login}/events_users", params={"filter[event_id]": str(event_id)}
        )
    except FortyTwoAPIError:
        return None
    rows = response.json()
    if isinstance(rows, list) and rows and isinstance(rows[0], dict):
        found = rows[0].get("id")
        return found if isinstance(found, int) else None
    return None
