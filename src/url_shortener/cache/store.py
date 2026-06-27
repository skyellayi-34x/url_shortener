import json
from pathlib import Path

from url_shortener.paths import cache_dir
from url_shortener.ttl import expiration_timestamp, is_expired


def ensure_dirs() -> None:
    cache_dir().mkdir(parents=True, exist_ok=True)


def _cache_path(hashcode: str) -> Path:
    return cache_dir() / f"{hashcode}.json"


def _read_record(hashcode: str) -> dict | None:
    path = _cache_path(hashcode)
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def read(hashcode: str) -> str | None:
    record = _read_record(hashcode)
    if record is None:
        return None

    if is_expired(record["expires_at"]):
        delete(hashcode)
        from url_shortener.database import store

        store.remove_hashcode_mapping(hashcode)
        return None

    return record["url"]


def write(
    hashcode: str,
    url: str,
    *,
    expires_at: float | None = None,
    record: dict | None = None,
) -> None:
    ensure_dirs()
    payload = record or {
        "hashcode": hashcode,
        "url": url,
        "created_at": 0,
        "access_count": 0,
        "expires_at": expires_at if expires_at is not None else expiration_timestamp(),
    }
    _cache_path(hashcode).write_text(json.dumps(payload), encoding="utf-8")


def delete(hashcode: str) -> None:
    path = _cache_path(hashcode)
    if path.exists():
        path.unlink()


def clear() -> None:
    directory = cache_dir()
    if not directory.exists():
        return
    for path in directory.glob("*.json"):
        path.unlink()
