"""Requests to the content repository.

Paths come from students: they are always percent-encoded, so that ``#``, ``?``
or ``%`` stay part of the file name instead of changing which file is meant.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from urllib.parse import quote

import httpx

from ...core.config import Settings
from .errors import GithubAuthError, GithubError

API_ROOT = "https://api.github.com"
_USER_AGENT = "ercluster"  # GitHub requires one


def contents_url(settings: Settings, path: str) -> str:
    return f"/repos/{settings.github_repo}/contents/{quote(path)}"


def repo_url(settings: Settings, tail: str) -> str:
    return f"/repos/{settings.github_repo}/{tail}"


@asynccontextmanager
async def github(settings: Settings, timeout: float = 20.0) -> AsyncIterator[httpx.AsyncClient]:
    """An authenticated client. Network failures become :class:`GithubError`."""
    headers = {
        "User-Agent": _USER_AGENT,
        "Authorization": f"Bearer {settings.github_write_token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    try:
        async with httpx.AsyncClient(
            base_url=API_ROOT, timeout=timeout, headers=headers, follow_redirects=True
        ) as client:
            yield client
    except httpx.HTTPError as exc:
        raise GithubError("GitHub unreachable") from exc


def expect(response: httpx.Response, *statuses: int) -> httpx.Response:
    if response.status_code in (401, 403):
        raise GithubAuthError("The server token was refused")
    if response.status_code not in statuses:
        raise GithubError(f"GitHub answered {response.status_code}")
    return response
