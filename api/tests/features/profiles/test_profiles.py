from __future__ import annotations

import pytest
import respx

API = "https://api.intra.42.fr"
CAMPUS = 61


@pytest.fixture
def intra():
    with respx.mock(assert_all_called=False) as mock:
        mock.post(f"{API}/oauth/token").respond(
            200, json={"access_token": "app", "expires_in": 7200}
        )
        for login, campus in (("alice", CAMPUS), ("bob", CAMPUS), ("newbie", CAMPUS), ("paris", 1)):
            mock.get(url__startswith=f"{API}/v2/users/{login}/locations_stats").respond(
                200, json={}
            )
            mock.get(f"{API}/v2/users/{login}").respond(
                200,
                json={
                    "id": 1,
                    "login": login,
                    "displayname": f"{login} from 42",
                    "wallet": 100,
                    "correction_point": 9,
                    "campus": [{"id": campus, "name": "Rome"}],
                    "image": {"link": "https://x/photo.jpg"},
                    "achievements": [{"name": "Welcome"}],
                },
            )
        mock.get(f"{API}/v2/users/ghost").respond(404)
        yield mock


@pytest.mark.parametrize("url", ["/profile", "/profile/bob"])
async def test_requires_login(anon, url):
    assert (await anon.get(url)).status_code == 401


async def test_own_profile(client, users, intra, new_post):
    post = await new_post()
    await client.post(f"/posts/{post['id']}/like")
    await client.post(f"/posts/{post['id']}/comments", json={"content": "ciao"})

    response = await client.get("/profile")
    body = response.json()
    assert response.headers["cache-control"] == "private, no-store"
    assert (body["is_me"], body["followable"], body["avatar_url"]) == (True, False, None)
    assert body["display_name"] == "alice from 42" and body["campus"] == "Rome"
    assert body["intra"]["wallet"] == 100 and body["intra"]["achievements"] == ["Welcome"]
    assert body["activity"] == {"posts": 1, "comments": 1, "daje_received": 1, "rsvps": 0}
    assert "photo.jpg" not in response.text


async def test_followed_student(client, intra):
    await client.post("/users/bob/follow")
    body = (await client.get("/profile/bob")).json()
    assert (body["followers"], body["is_following"], body["followable"]) == (1, True, True)


async def test_student_without_an_account(client, intra):
    body = (await client.get("/profile/newbie")).json()
    assert body["followable"] is False and body["activity"]["posts"] == 0


@pytest.mark.parametrize("login", ["paris", "ghost"])
async def test_other_campus_and_unknown_look_the_same(client, intra, login):
    response = await client.get(f"/profile/{login}")
    assert response.status_code == 404
    assert response.json()["detail"] == "Studente non trovato"


async def test_42_unavailable(client, intra):
    intra.get(f"{API}/v2/users/down").respond(403)
    assert (await client.get("/profile/down")).status_code == 503
