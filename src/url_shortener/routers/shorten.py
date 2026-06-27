from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel, HttpUrl

from url_shortener.services import shorten as shorten_service

router = APIRouter()


class ShortenRequest(BaseModel):
    url: HttpUrl
    custom_url: str = ""


class ShortenResponse(BaseModel):
    short_url: str
    creation_time: str


@router.post("/shorten", response_model=None)
def shorten(payload: ShortenRequest) -> ShortenResponse | JSONResponse:
    result = shorten_service.shorten_url(
        long_url=str(payload.url),
        custom_url=payload.custom_url,
    )

    if isinstance(result, shorten_service.ShortenError):
        content: dict[str, str] = {"message": result.message}
        if result.accepted_shortened_url is not None:
            content["accepted_shortened_url"] = result.accepted_shortened_url
        return JSONResponse(
            status_code=result.status_code,
            content=content,
        )

    return ShortenResponse(
        short_url=result.short_url,
        creation_time=result.creation_time,
    )
