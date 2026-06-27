from dataclasses import dataclass
from datetime import UTC, datetime


@dataclass(frozen=True)
class ShortUrlMetadata:
    hashcode: str
    url: str
    created_at: float
    access_count: int
    expires_at: float


def format_creation_time(timestamp: float) -> str:
    return datetime.fromtimestamp(timestamp, tz=UTC).isoformat()
