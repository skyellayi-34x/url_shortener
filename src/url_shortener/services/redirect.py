from url_shortener.cache import store as cache_store
from url_shortener.concurrency import run_in_thread
from url_shortener.database import store


def resolve_long_url(hashcode: str) -> str | None:
    def _resolve() -> str | None:
        url = cache_store.read(hashcode)
        if url is not None:
            store.increment_access_count(hashcode)
        return url

    return run_in_thread(_resolve)
