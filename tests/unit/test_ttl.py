from unittest.mock import patch

from url_shortener.cache import store as cache_store
from url_shortener.database import store
from url_shortener.ttl import TTL_SECONDS


def test_cache_record_includes_expiration():
    with patch("url_shortener.ttl.now", return_value=1000.0):
        cache_store.write("Timed1", "https://example.com/page")

    record = cache_store._read_record("Timed1")
    assert record is not None
    assert "created_at" in record
    assert record["access_count"] == 0
    assert record["expires_at"] == 1000.0 + TTL_SECONDS


def test_expired_cache_entry_is_deleted_on_read():
    cache_store.write("Expired1", "https://example.com/old", expires_at=100.0)

    with patch("url_shortener.ttl.now", return_value=200.0):
        assert cache_store.read("Expired1") is None

    assert cache_store._read_record("Expired1") is None


def test_expired_database_entry_is_deleted_on_lookup():
    with patch("url_shortener.ttl.now", return_value=1000.0):
        store.create_mapping("ExpiredDb", "https://example.com/old")

    with patch("url_shortener.ttl.now", return_value=1000.0 + TTL_SECONDS + 1):
        assert store.get_url_by_hash("ExpiredDb") is None
        assert cache_store.read("ExpiredDb") is None


def test_expired_hashcode_can_be_reused():
    with patch("url_shortener.ttl.now", return_value=1000.0):
        assert store.create_mapping("Reuse1", "https://example.com/first") is not None

    with patch("url_shortener.ttl.now", return_value=1000.0 + TTL_SECONDS + 1):
        assert store.get_url_by_hash("Reuse1") is None
        metadata = store.create_mapping("Reuse1", "https://example.com/second")
        assert metadata is not None
        assert store.get_url_by_hash("Reuse1") == "https://example.com/second"
