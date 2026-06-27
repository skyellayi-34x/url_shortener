import concurrent.futures

import pytest
from fastapi.testclient import TestClient

from url_shortener.app import app


@pytest.fixture
def client():
    return TestClient(app)


def test_shorten_writes_to_database_and_cache(client, tmp_path):
    long_url = "https://example.com/persist"
    response = client.post(
        "/shorten",
        json={"url": long_url, "custom_url": "Persist1"},
    )
    assert response.status_code == 200

    database_file = tmp_path / "database" / "by_hash" / "Persist1.json"
    cache_file = tmp_path / "cache" / "Persist1.json"
    assert database_file.exists()
    assert cache_file.exists()


def test_concurrent_custom_urls_for_same_long_url(client):
    long_url = "https://example.com/race"
    custom_urls = [f"Race{index}" for index in range(10)]

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
        futures = [
            executor.submit(
                client.post,
                "/shorten",
                json={"url": long_url, "custom_url": custom_url},
            )
            for custom_url in custom_urls
        ]
        responses = [future.result() for future in futures]

    assert all(response.status_code == 200 for response in responses)
    hashcodes = {response.json()["short_url"] for response in responses}
    assert len(hashcodes) == 10


def test_concurrent_same_custom_url_for_different_long_urls(client):
    custom_url = "HotLink"
    long_urls = [f"https://example.com/race/{index}" for index in range(10)]

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
        futures = [
            executor.submit(
                client.post,
                "/shorten",
                json={"url": long_url, "custom_url": custom_url},
            )
            for long_url in long_urls
        ]
        responses = [future.result() for future in futures]

    successes = [response for response in responses if response.status_code == 200]
    failures = [response for response in responses if response.status_code == 409]

    assert len(successes) == 1
    assert len(failures) == 9
    for response in failures:
        assert response.json()["accepted_shortened_url"] == "url_shortener/HotLink"


def test_concurrent_shorten_produces_unique_hashcodes(client):
    urls = [f"https://example.com/concurrent/{index}" for index in range(20)]

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
        futures = [
            executor.submit(
                client.post,
                "/shorten",
                json={"url": url, "custom_url": ""},
            )
            for url in urls
        ]
        responses = [future.result() for future in futures]

    hashcodes = [response.json()["short_url"].split("/", 1)[1] for response in responses]
    assert all(response.status_code == 200 for response in responses)
    assert len(hashcodes) == len(set(hashcodes))
