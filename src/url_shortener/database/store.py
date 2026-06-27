import hashlib
import json
from concurrent.futures import wait

from url_shortener.cache import store as cache_store
from url_shortener.concurrency import creation_lock, get_io_executor
from url_shortener.models import ShortUrlMetadata
from url_shortener.paths import database_dir
from url_shortener import ttl


def ensure_dirs() -> None:
    root = database_dir()
    root.mkdir(parents=True, exist_ok=True)
    (root / "by_hash").mkdir(parents=True, exist_ok=True)
    (root / "by_url").mkdir(parents=True, exist_ok=True)


def _url_key(url: str) -> str:
    return hashlib.sha256(url.encode()).hexdigest()


def _hash_path(hashcode: str):
    return database_dir() / "by_hash" / f"{hashcode}.json"


def _url_path(url: str):
    return database_dir() / "by_url" / f"{_url_key(url)}.json"


def _load_hash_record(hashcode: str) -> dict | None:
    path = _hash_path(hashcode)
    if not path.exists() or path.stat().st_size == 0:
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, KeyError):
        return None


def _record_to_metadata(record: dict) -> ShortUrlMetadata:
    return ShortUrlMetadata(
        hashcode=record["hashcode"],
        url=record["url"],
        created_at=record["created_at"],
        access_count=record.get("access_count", 0),
        expires_at=record["expires_at"],
    )


def _is_record_expired(record: dict) -> bool:
    expires_at = record.get("expires_at")
    return expires_at is not None and ttl.is_expired(expires_at)


def _purge_expired_hashcode(hashcode: str) -> None:
    remove_hashcode_mapping(hashcode)
    cache_store.delete(hashcode)


def get_hashcodes_by_url(url: str) -> list[str]:
    path = _url_path(url)
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    active: list[str] = []
    for hashcode in data.get("hashcodes", []):
        if get_url_by_hash(hashcode) is not None:
            active.append(hashcode)
    if active != data.get("hashcodes", []):
        data["hashcodes"] = active
        if active:
            path.write_text(json.dumps(data), encoding="utf-8")
        else:
            path.unlink(missing_ok=True)
    return active


def get_hash_by_url(url: str) -> str | None:
    hashcodes = get_hashcodes_by_url(url)
    return hashcodes[0] if hashcodes else None


def get_url_by_hash(hashcode: str) -> str | None:
    metadata = get_metadata(hashcode)
    return metadata.url if metadata is not None else None


def get_metadata(hashcode: str) -> ShortUrlMetadata | None:
    record = _load_hash_record(hashcode)
    if record is None:
        return None
    if _is_record_expired(record):
        _purge_expired_hashcode(hashcode)
        return None
    return _record_to_metadata(record)


def is_hash_taken(hashcode: str) -> bool:
    return get_url_by_hash(hashcode) is not None


def _write_hash_record(record: dict) -> None:
    hashcode = record["hashcode"]
    path = _hash_path(hashcode)
    temp_path = path.with_suffix(".tmp")
    temp_path.write_text(json.dumps(record), encoding="utf-8")
    temp_path.replace(path)


def _append_url_hashcode(url: str, hashcode: str) -> None:
    path = _url_path(url)
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        hashcodes = data.get("hashcodes", [])
        if hashcode not in hashcodes:
            hashcodes.append(hashcode)
        data["hashcodes"] = hashcodes
    else:
        data = {"url": url, "hashcodes": [hashcode]}
    path.write_text(json.dumps(data), encoding="utf-8")


def _build_record(hashcode: str, url: str, created_at: float, expires_at: float) -> dict:
    return {
        "hashcode": hashcode,
        "url": url,
        "created_at": created_at,
        "access_count": 0,
        "expires_at": expires_at,
    }


def _write_database_files(record: dict) -> None:
    _write_hash_record(record)
    _append_url_hashcode(record["url"], record["hashcode"])


def remove_hashcode_mapping(hashcode: str) -> None:
    record = _load_hash_record(hashcode)
    if record is not None:
        url = record.get("url")
        if url:
            path = _url_path(url)
            if path.exists():
                data = json.loads(path.read_text(encoding="utf-8"))
                hashcodes = [code for code in data.get("hashcodes", []) if code != hashcode]
                if hashcodes:
                    data["hashcodes"] = hashcodes
                    path.write_text(json.dumps(data), encoding="utf-8")
                else:
                    path.unlink(missing_ok=True)
    _hash_path(hashcode).unlink(missing_ok=True)


def save_mapping(hashcode: str, url: str) -> float:
    created_at = ttl.now()
    expires_at = ttl.expiration_timestamp(created_at)
    record = _build_record(hashcode, url, created_at, expires_at)
    ensure_dirs()
    cache_store.ensure_dirs()
    executor = get_io_executor()
    futures = [
        executor.submit(_write_database_files, record),
        executor.submit(cache_store.write, hashcode, url, record=record),
    ]
    wait(futures)
    for future in futures:
        future.result()
    return created_at


def increment_access_count(hashcode: str) -> None:
    with creation_lock():
        record = _load_hash_record(hashcode)
        if record is None or _is_record_expired(record):
            return
        record["access_count"] = record.get("access_count", 0) + 1
        _write_hash_record(record)


def create_mapping(hashcode: str, url: str) -> ShortUrlMetadata | None:
    """
    Atomically create a mapping if the hashcode is available.
    Returns metadata on success, or None if another URL owns the hashcode.
    """
    with creation_lock():
        existing = get_metadata(hashcode)
        if existing is not None:
            if existing.url == url:
                return existing
            return None

        created_at = save_mapping(hashcode, url)
        metadata = get_metadata(hashcode)
        assert metadata is not None
        return metadata


def clear() -> None:
    root = database_dir()
    if root.exists():
        for folder in ("by_hash", "by_url"):
            directory = root / folder
            if directory.exists():
                for path in directory.glob("*.json"):
                    path.unlink()
    cache_store.clear()
