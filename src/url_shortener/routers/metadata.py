from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from url_shortener.services import metadata as metadata_service

router = APIRouter(tags=["metadata"])


class MetadataResponse(BaseModel):
    creation_time: str
    access_count: int


@router.get("/url_shortener/{hashcode}/metadata", response_model=MetadataResponse)
def get_short_url_metadata(hashcode: str) -> MetadataResponse:
    metadata = metadata_service.get_short_url_metadata(hashcode)
    if metadata is None:
        raise HTTPException(status_code=404, detail="Short URL not found")

    result = metadata_service.format_metadata(metadata)
    return MetadataResponse(
        creation_time=result.creation_time,
        access_count=result.access_count,
    )
