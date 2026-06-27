import pytest
from fastapi.testclient import TestClient

from url_shortener.app import app


@pytest.fixture
def client():
    return TestClient(app)


def test_redirect_to_long_url(client):
    long_url = "https://example.com/target/page"
    shorten = client.post(
        "/shorten",
        json={"url": long_url, "custom_url": "GoHere1"},
    )
    hashcode = shorten.json()["short_url"].split("/", 1)[1]

    response = client.get(f"/url_shortener/{hashcode}", follow_redirects=False)
    assert response.status_code == 302
    assert response.headers["location"] == long_url


def test_redirect_unknown_hashcode(client):
    response = client.get("/url_shortener/missing", follow_redirects=False)
    assert response.status_code == 404


def test_redirect_reads_cache_only(client, tmp_path):
    long_url = "https://example.com/cache-only"
    client.post(
        "/shorten",
        json={"url": long_url, "custom_url": "CacheHit"},
    )

    database_file = tmp_path / "database" / "by_hash" / "CacheHit.json"
    cache_file = tmp_path / "cache" / "CacheHit.json"
    database_file.unlink()

    response = client.get("/url_shortener/CacheHit", follow_redirects=False)
    assert response.status_code == 302
    assert response.headers["location"] == long_url
    assert cache_file.exists()


def test_metadata_endpoint(client):
    created = client.post(
        "/shorten",
        json={"url": "https://example.com/meta", "custom_url": "MetaLink"},
    )
    assert created.status_code == 200
    creation_time = created.json()["creation_time"]

    response = client.get("/url_shortener/MetaLink/metadata")
    assert response.status_code == 200
    assert response.json() == {
        "creation_time": creation_time,
        "access_count": 0,
    }


def test_metadata_includes_redirect_access_count(client):
    client.post(
        "/shorten",
        json={"url": "https://example.com/access", "custom_url": "Access1"},
    )
    client.get("/url_shortener/Access1", follow_redirects=False)
    client.get("/url_shortener/Access1", follow_redirects=False)

    response = client.get("/url_shortener/Access1/metadata")
    assert response.status_code == 200
    assert response.json()["access_count"] == 2


def test_metadata_unknown_hashcode(client):
    response = client.get("/url_shortener/missing/metadata")
    assert response.status_code == 404
