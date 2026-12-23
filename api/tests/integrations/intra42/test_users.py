from __future__ import annotations

import pytest
from httpx import Response

from app.integrations.intra42.errors import IntraUserNotFound
from app.integrations.intra42.stats import IntraStats
from app.integrations.intra42.users import IntraUsers

from .conftest import API


def _mock_alice(intra, stats_status=200):
    intra.get(f"{API}/v2/users/alice").mock(
        return_value=Response(200, json={"id": 1, "login": "alice", "wallet": 30})
    )
    intra.get(url__startswith=f"{API}/v2/users/alice/locations_stats").mock(
        return_value=Response(stats_status, json={"2022-03-01": "01:00:00.000000"})
    )


@pytest.mark.parametrize("status, seconds", [(200, 3600), (403, None)])
async def test_profile_survives_a_failed_cluster_request(intra, settings, status, seconds):
    _mock_alice(intra, status)
    info = await IntraUsers(settings).profile("Alice")
    assert (info.login, info.wallet, info.cluster_seconds) == ("alice", 30, seconds)


async def test_unknown_or_unsafe_login(intra, settings):
    intra.get(f"{API}/v2/users/ghost").mock(return_value=Response(404))
    users = IntraUsers(settings)
    for login in ("ghost", "../me"):
        with pytest.raises(IntraUserNotFound):
            await users.profile(login)


async def test_search_is_best_effort(intra, settings):
    intra.get(url__startswith=f"{API}/v2/users?").mock(
        return_value=Response(200, json=[{"login": "alice", "displayname": "Alice"}])
    )
    users = IntraUsers(settings)
    assert [p.login for p in await users.search_logins("AL")] == ["alice"]
    assert await users.search_logins("a") == []


async def test_stats_snapshot_and_total_failure(intra, settings):
    _mock_alice(intra)
    intra.get(f"{API}/v2/users/bob").mock(return_value=Response(404))
    stats = IntraStats(settings)
    await stats.refresh(["alice", "bob"])
    snapshot = stats.get([])
    assert snapshot.wallet == {"alice": 30} and snapshot.cluster == {"alice": 3600}
    await stats.refresh(["bob"])
    assert stats.get([]) is snapshot


async def test_profile_reads_nested_payload(intra, settings):
    payload = {
        "id": 1,
        "login": "alice",
        "campus": [{"id": 61, "name": "Roma"}],
        "campus_users": [{"campus_id": 61, "is_primary": True}],
        "cursus_users": [{"cursus_id": 21, "level": 4.5, "grade": "Cadet"}],
        "projects_users": [
            {"status": "in_progress", "cursus_ids": [21], "project": {"name": "libft"}}
        ],
        "achievements": [{"name": "Welcome"}],
    }
    intra.get(f"{API}/v2/users/alice").mock(return_value=Response(200, json=payload))
    intra.get(url__startswith=f"{API}/v2/users/alice/locations_stats").mock(
        return_value=Response(200, json={})
    )
    info = await IntraUsers(settings).profile("alice")
    assert (info.campus, info.campus_ids) == ("Roma", frozenset({61}))
    assert (info.level, info.grade) == (4.5, "Cadet")
    assert [p.name for p in info.projects] == ["libft"]
    assert info.achievements == ("Welcome",)
