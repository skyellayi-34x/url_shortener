import pytest
from fastapi.testclient import TestClient

from url_shortener.app import app


@pytest.fixture
def client():
    return TestClient(app)


def test_shorten_url(client):
    response = client.post(
        "/shorten",
        json={"url": "https://example.com/very/long/path"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["short_url"].startswith("url_shortener/")
    assert len(data["short_url"].split("/", 1)[1]) == 7
    assert "creation_time" in data


def test_shorten_same_url_returns_same_hash(client):
    payload = {"url": "https://example.com/page"}
    first = client.post("/shorten", json=payload).json()
    second = client.post("/shorten", json=payload).json()
    assert first == second


def test_shorten_with_custom_url(client):
    response = client.post(
        "/shorten",
        json={
            "url": "https://example.com/custom",
            "custom_url": "MyLink42",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["short_url"] == "url_shortener/MyLink42"
    assert data["creation_time"]


def test_shorten_with_invalid_custom_url(client):
    response = client.post(
        "/shorten",
        json={
            "url": "https://example.com/custom",
            "custom_url": "bad-url!",
        },
    )
    assert response.status_code == 400
    assert response.json() == {
        "message": "Only alphanumeric characters are allowed.",
    }


def test_shorten_with_empty_custom_url_uses_hash(client):
    long_url = "https://example.com/hashed"
    first = client.post("/shorten", json={"url": long_url, "custom_url": ""}).json()
    second = client.post("/shorten", json={"url": long_url}).json()
    assert first == second
