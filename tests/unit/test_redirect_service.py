from url_shortener.cache import store as cache_store
from url_shortener.database import store
from url_shortener.services import redirect as redirect_service


def test_resolve_long_url_reads_from_cache():
    store.create_mapping("GoHere1", "https://example.com/target")
    assert redirect_service.resolve_long_url("GoHere1") == "https://example.com/target"


def test_resolve_long_url_missing_hashcode():
    assert redirect_service.resolve_long_url("missing") is None


def test_redirect_increments_access_count():
    store.create_mapping("CountMe", "https://example.com/count")
    redirect_service.resolve_long_url("CountMe")
    redirect_service.resolve_long_url("CountMe")

    metadata = store.get_metadata("CountMe")
    assert metadata is not None
    assert metadata.access_count == 2


def test_get_metadata_returns_creation_time_and_access_count():
    store.create_mapping("Meta1", "https://example.com/meta")
    metadata = store.get_metadata("Meta1")

    assert metadata is not None
    assert metadata.created_at > 0
    assert metadata.access_count == 0
