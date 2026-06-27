from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from url_shortener.app import app
from url_shortener.ttl import TTL_SECONDS


@pytest.fixture
def client():
    return TestClient(app)


def test_expired_short_url_returns_not_found(client):
    with patch("url_shortener.ttl.now", return_value=1000.0):
        client.post(
            "/shorten",
            json={"url": "https://example.com/ttl", "custom_url": "ExpireMe"},
        )

    with patch("url_shortener.ttl.now", return_value=1000.0 + TTL_SECONDS + 1):
        response = client.get("/url_shortener/ExpireMe", follow_redirects=False)

    assert response.status_code == 404
