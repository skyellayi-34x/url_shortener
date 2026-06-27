import os
import time

TTL_SECONDS = int(os.getenv("URL_SHORTENER_TTL_SECONDS", "300"))


def now() -> float:
    return time.time()


def expiration_timestamp(from_time: float | None = None) -> float:
    return (from_time or now()) + TTL_SECONDS


def is_expired(expires_at: float, at_time: float | None = None) -> bool:
    return (at_time or now()) >= expires_at
