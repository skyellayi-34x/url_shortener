import hashlib

_ALPHANUM = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"


def hash_url(url: str, *, salt: int = 0) -> str:
    """Hash a URL to a 7-character alphanumeric code."""
    payload = f"{url}:{salt}" if salt else url
    digest = hashlib.sha256(payload.encode()).digest()
    num = int.from_bytes(digest[:8], "big")
    chars: list[str] = []
    for _ in range(7):
        chars.append(_ALPHANUM[num % 62])
        num //= 62
    return "".join(reversed(chars))
