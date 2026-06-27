from dataclasses import dataclass

from url_shortener.concurrency import run_in_thread
from url_shortener.database import store
from url_shortener.models import ShortUrlMetadata, format_creation_time


@dataclass(frozen=True)
class MetadataResult:
    creation_time: str
    access_count: int


def get_short_url_metadata(hashcode: str) -> ShortUrlMetadata | None:
    return run_in_thread(store.get_metadata, hashcode)


def format_metadata(metadata: ShortUrlMetadata) -> MetadataResult:
    return MetadataResult(
        creation_time=format_creation_time(metadata.created_at),
        access_count=metadata.access_count,
    )
