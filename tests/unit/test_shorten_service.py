from url_shortener.services import shorten as shorten_service
from url_shortener.services.hashing import hash_url


def test_shorten_rejects_invalid_custom_url():
    result = shorten_service._shorten_url_impl(
        "https://example.com/page",
        custom_url="bad!",
    )
    assert isinstance(result, shorten_service.ShortenError)
    assert result.status_code == 400


def test_shorten_with_custom_url():
    result = shorten_service._shorten_url_impl(
        "https://example.com/custom",
        custom_url="MyLink42",
    )
    assert isinstance(result, shorten_service.ShortenSuccess)
    assert result.short_url == "url_shortener/MyLink42"
    assert result.creation_time


def test_same_long_url_allows_multiple_custom_urls():
    long_url = "https://example.com/shared"
    first = shorten_service._shorten_url_impl(long_url, custom_url="LinkOne")
    second = shorten_service._shorten_url_impl(long_url, custom_url="LinkTwo")

    assert first.short_url == "url_shortener/LinkOne"
    assert second.short_url == "url_shortener/LinkTwo"


def test_same_custom_url_same_long_url_is_idempotent():
    long_url = "https://example.com/shared"
    first = shorten_service._shorten_url_impl(long_url, custom_url="Stable1")
    second = shorten_service._shorten_url_impl(long_url, custom_url="Stable1")

    assert first.short_url == second.short_url == "url_shortener/Stable1"
    assert first.creation_time == second.creation_time


def test_same_custom_url_different_long_urls_returns_error():
    first = shorten_service._shorten_url_impl(
        "https://example.com/first",
        custom_url="Shared1",
    )
    second = shorten_service._shorten_url_impl(
        "https://example.com/second",
        custom_url="Shared1",
    )

    assert isinstance(first, shorten_service.ShortenSuccess)
    assert isinstance(second, shorten_service.ShortenError)
    assert second.status_code == 409
    assert second.accepted_shortened_url == "url_shortener/Shared1"


def test_auto_hash_is_idempotent():
    long_url = "https://example.com/auto"
    first = shorten_service._shorten_url_impl(long_url)
    second = shorten_service._shorten_url_impl(long_url)

    expected_url = f"url_shortener/{hash_url(long_url)}"
    assert first.short_url == second.short_url == expected_url
    assert first.creation_time == second.creation_time
