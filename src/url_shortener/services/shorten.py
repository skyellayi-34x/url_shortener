from dataclasses import dataclass

from url_shortener.concurrency import run_in_thread
from url_shortener.database import store
from url_shortener.models import ShortUrlMetadata, format_creation_time
from url_shortener.services.hashing import hash_url


@dataclass(frozen=True)
class ShortenSuccess:
    short_url: str
    creation_time: str


@dataclass(frozen=True)
class ShortenError:
    status_code: int
    message: str
    accepted_shortened_url: str | None = None


def _shortened(hashcode: str) -> str:
    return f"url_shortener/{hashcode}"


def _success_from_metadata(metadata: ShortUrlMetadata) -> ShortenSuccess:
    return ShortenSuccess(
        short_url=_shortened(metadata.hashcode),
        creation_time=format_creation_time(metadata.created_at),
    )


def _shorten_url_impl(
    long_url: str,
    custom_url: str = "",
) -> ShortenSuccess | ShortenError:
    if custom_url and not custom_url.isalnum():
        return ShortenError(
            status_code=400,
            message="Only alphanumeric characters are allowed.",
        )

    if custom_url:
        metadata = store.create_mapping(custom_url, long_url)
        if metadata is not None:
            return _success_from_metadata(metadata)

        accepted_url = store.get_url_by_hash(custom_url)
        return ShortenError(
            status_code=409,
            message=(
                f"Custom URL is already in use for another long URL: {accepted_url}"
            ),
            accepted_shortened_url=_shortened(custom_url),
        )

    auto_hash = hash_url(long_url)
    existing = store.get_metadata(auto_hash)
    if existing is not None and existing.url == long_url:
        return _success_from_metadata(existing)

    salt = 0
    while True:
        candidate = hash_url(long_url, salt=salt)
        existing = store.get_metadata(candidate)
        if existing is not None and existing.url == long_url:
            return _success_from_metadata(existing)
        metadata = store.create_mapping(candidate, long_url)
        if metadata is not None:
            return _success_from_metadata(metadata)
        salt += 1


def shorten_url(
    long_url: str,
    custom_url: str = "",
) -> ShortenSuccess | ShortenError:
    return run_in_thread(_shorten_url_impl, long_url, custom_url)
