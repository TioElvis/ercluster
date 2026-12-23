from __future__ import annotations

import pytest
import respx
from httpx import Response

from app.core.config import get_settings

API = "https://api.intra.42.fr"


@pytest.fixture
def intra():
    """A mocked 42 API with the app token already available."""
    with respx.mock(assert_all_called=False) as mock:
        mock.post(f"{API}/oauth/token").mock(
            return_value=Response(200, json={"access_token": "app", "expires_in": 7200})
        )
        yield mock


@pytest.fixture
def settings():
    return get_settings()
