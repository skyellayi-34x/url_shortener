from url_shortener.cache import store as cache_store
from url_shortener.database import store


def test_cache_write_and_read():
    store.create_mapping("Cache1", "https://example.com/page")
    assert cache_store.read("Cache1") == "https://example.com/page"


def test_cache_read_missing_hashcode():
    assert cache_store.read("missing") is None


def test_create_mapping_persists_to_database_and_cache():
    metadata = store.create_mapping("DbTest1", "https://example.com/db")
    assert metadata is not None
    assert metadata.hashcode == "DbTest1"
    assert store.get_url_by_hash("DbTest1") == "https://example.com/db"
    assert cache_store.read("DbTest1") == "https://example.com/db"


def test_create_mapping_is_idempotent_for_same_url():
    url = "https://example.com/same"
    first = store.create_mapping("Same1", url)
    second = store.create_mapping("Same1", url)
    assert first is not None and second is not None
    assert first.created_at == second.created_at


def test_create_mapping_rejects_hashcode_used_by_different_url():
    assert store.create_mapping("Taken1", "https://example.com/first") is not None
    assert store.create_mapping("Taken1", "https://example.com/second") is None
    assert store.get_url_by_hash("Taken1") == "https://example.com/first"


def test_one_long_url_can_have_multiple_hashcodes():
    long_url = "https://example.com/multi"
    assert store.create_mapping("Multi1", long_url) is not None
    assert store.create_mapping("Multi2", long_url) is not None
    assert store.get_hashcodes_by_url(long_url) == ["Multi1", "Multi2"]
