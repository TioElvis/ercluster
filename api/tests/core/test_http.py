"""Request guard, security headers, client IP and rate limiter."""

from __future__ import annotations

from types import SimpleNamespace

from app.core.middleware import MAX_BODY_BYTES
from app.core.ratelimit import FixedWindowRateLimiter, client_ip

FRONTEND = "http://localhost:3000"


async def test_health_and_security_headers(anon):
    resp = await anon.get("/health")
    assert resp.json()["service"] == "ercluster-api"
    assert resp.headers["X-Content-Type-Options"] == "nosniff"
    assert resp.headers["X-Frame-Options"] == "DENY"
    assert "Content-Security-Policy" in resp.headers


async def test_chunked_body_over_cap_is_rejected(anon):
    async def chunks():
        for _ in range(MAX_BODY_BYTES // 1024 + 8):
            yield b"x" * 1024

    resp = await anon.post("/_echo", content=chunks())
    assert resp.status_code == 413


async def test_declared_oversize_body_is_rejected(anon):
    resp = await anon.post("/_echo", content=b"x" * (MAX_BODY_BYTES + 1))
    assert resp.status_code == 413


async def test_cross_origin_write_is_rejected(anon):
    bad = await anon.post("/_echo", json={}, headers={"Origin": "https://evil.example"})
    assert bad.status_code == 403
    assert (await anon.post("/_echo", json={}, headers={"Origin": FRONTEND})).status_code == 200
    assert (await anon.post("/_echo", json={})).status_code == 200  # non-browser client


async def test_cross_origin_read_passes_the_guard(anon):
    resp = await anon.get("/health", headers={"Origin": "https://evil.example"})
    assert resp.status_code == 200  # CORS keeps the response unreadable cross-site


def _req(xff: str | None):
    headers = {"x-forwarded-for": xff} if xff else {}
    return SimpleNamespace(headers=headers, client=SimpleNamespace(host="10.0.0.1"))


def test_client_ip():
    assert client_ip(_req("6.6.6.6, 1.2.3.4"), hops=1) == "1.2.3.4"
    assert client_ip(_req("9.9.9.9, 1.2.3.4, 172.70.0.1"), hops=2) == "1.2.3.4"
    assert client_ip(_req(None), hops=1) == "10.0.0.1"
    assert client_ip(_req("1.2.3.4"), hops=0) == "10.0.0.1"
    assert client_ip(_req("1.2.3.4"), hops=2) == "10.0.0.1"


def test_limiter_sweeps_idle_keys():
    limiter = FixedWindowRateLimiter(max_requests=5, window_seconds=0.0)
    for i in range(300):
        limiter.check_key(f"k{i}")
    assert len(limiter._hits) < 300


async def test_docs_page_can_load_its_scripts(anon):
    resp = await anon.get("/docs")
    assert resp.status_code == 200
    assert "Content-Security-Policy" not in resp.headers
    assert resp.headers["X-Frame-Options"] == "DENY"
