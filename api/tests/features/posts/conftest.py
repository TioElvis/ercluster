from __future__ import annotations

import pytest


@pytest.fixture
def new_post(client):
    async def _create(**overrides) -> dict:
        payload = {"title": "Titolo", "content": "In cluster alle 15!", "category": "studio"}
        response = await client.post("/posts", json=payload | overrides)
        assert response.status_code == 201, response.text
        return response.json()

    return _create
