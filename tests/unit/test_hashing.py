import hashlib

from url_shortener.services.hashing import hash_url


def test_hash_url_is_seven_alphanumerals():
    code = hash_url("https://example.com")
    assert len(code) == 7
    assert code.isalnum()


def test_hash_url_is_deterministic():
    url = "https://example.com/path"
    assert hash_url(url) == hash_url(url)


def test_hash_url_salt_changes_output():
    url = "https://example.com/path"
    assert hash_url(url, salt=0) != hash_url(url, salt=1)


def test_hash_url_known_value():
    digest = hashlib.sha256(b"https://example.com").digest()
    num = int.from_bytes(digest[:8], "big")
    alphabet = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
    expected = "".join(
        alphabet[(num // (62**i)) % 62] for i in reversed(range(7))
    )
    assert hash_url("https://example.com") == expected
