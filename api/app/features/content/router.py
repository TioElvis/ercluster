"""Materiale and Archivio: browsing, downloading, adding and deleting."""

from __future__ import annotations

import re
from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from ...core import ratelimit
from ...core.deps import SessionDep, SettingsDep, per_app
from ...integrations.github.errors import GithubAuthError, GithubError
from ..auth.deps import CurrentUser
from . import service
from .schemas import (
    ContentFile,
    ContentList,
    ContentStatus,
    ContributeIn,
    ContributeOut,
    DeleteIn,
    DeleteOut,
    Section,
)
from .store import ContentStore, mime_of

router = APIRouter(prefix="/content", tags=["content"])

Store = Annotated[ContentStore, Depends(per_app(ContentStore))]
Path512 = Annotated[str, Query(min_length=1, max_length=512)]

# Shown by the browser; everything else (Office, ZIP, SVG, ...) is downloaded.
_INLINE = {"application/pdf", "image/png", "image/jpeg", "image/gif", "image/webp"}


def _private_cache(response: Response, settings: SettingsDep) -> None:
    response.headers["Cache-Control"] = f"private, max-age={settings.http_cache_seconds}"


def _disposition(kind: str, filename: str) -> str:
    """No header injection: a cleaned ASCII name plus the real one, encoded."""
    plain = re.sub(r'[\\"\x00-\x1f\x7f]+', "_", filename.encode("ascii", "ignore").decode())
    return f"{kind}; filename=\"{plain or 'file'}\"; filename*=UTF-8''{quote(filename)}"


def _write_failed(exc: Exception) -> HTTPException:
    if isinstance(exc, service.UploadInvalid):
        return HTTPException(exc.status, exc.detail)
    if isinstance(exc, GithubAuthError):
        return HTTPException(
            409, "GitHub ha negato l'operazione (token del server senza accesso in scrittura)."
        )
    return HTTPException(502, "GitHub ha rifiutato l'operazione, riprova.")


@router.get("/status", response_model=ContentStatus)
async def content_status(settings: SettingsDep, user: CurrentUser) -> ContentStatus:
    return ContentStatus(
        can_archive=settings.is_special_user(user.login),
        max_upload_mb=settings.max_upload_mb,
    )


@router.post("/contribute", response_model=ContributeOut)
async def contribute(
    session: SessionDep,
    user: CurrentUser,
    settings: SettingsDep,
    store: Store,
    data: ContributeIn,
) -> ContributeOut:
    ratelimit.upload_limiter.check_key(f"user:{user.id}")
    try:
        return await service.contribute(session, settings, store, user, data)
    except (service.UploadInvalid, GithubError) as exc:
        raise _write_failed(exc) from exc


@router.post("/delete", response_model=DeleteOut)
async def delete(
    session: SessionDep,
    user: CurrentUser,
    settings: SettingsDep,
    store: Store,
    data: DeleteIn,
) -> DeleteOut:
    try:
        return await service.delete(session, settings, store, user, data)
    except (service.UploadInvalid, GithubError) as exc:
        raise _write_failed(exc) from exc


@router.get(
    "/{section}", response_model=ContentList, dependencies=[Depends(_private_cache)]
)
async def list_content(
    session: SessionDep,
    user: CurrentUser,
    settings: SettingsDep,
    store: Store,
    section: Section,
) -> ContentList:
    listing = await store.listing(section)
    return await service.with_permissions(session, settings, user, listing)


@router.get(
    "/{section}/raw", response_model=ContentFile, dependencies=[Depends(_private_cache)]
)
async def read_text(
    user: CurrentUser, store: Store, section: Section, path: Path512
) -> ContentFile:
    return await store.text(section, path)


@router.get("/{section}/file")
async def serve_file(
    user: CurrentUser,
    settings: SettingsDep,
    store: Store,
    section: Section,
    path: Path512,
    download: bool = Query(False),
) -> Response:
    """Images and PDFs inline, the rest (or ``download=1``) as an attachment."""
    data = await store.file(section, path)
    name = path.rsplit("/", 1)[-1]
    mime = mime_of(name)
    inline = not download and mime in _INLINE
    headers = {
        "Content-Disposition": _disposition("inline" if inline else "attachment", name),
        "X-Content-Type-Options": "nosniff",
        # The web app, another origin, shows PDFs in an <iframe>.
        "Content-Security-Policy": f"frame-ancestors 'self' {settings.frontend_url}"
        if inline and mime == "application/pdf"
        else "default-src 'none'",
    }
    response = Response(content=data, media_type=mime, headers=headers)
    _private_cache(response, settings)
    return response
