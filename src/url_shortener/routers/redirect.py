from fastapi import APIRouter, HTTPException
from fastapi.responses import RedirectResponse

from url_shortener.services import redirect as redirect_service

router = APIRouter(tags=["redirect"])


@router.get("/url_shortener/{hashcode}")
def redirect_to_long_url(hashcode: str) -> RedirectResponse:
    long_url = redirect_service.resolve_long_url(hashcode)
    if long_url is None:
        raise HTTPException(status_code=404, detail="Short URL not found")
    return RedirectResponse(url=long_url, status_code=302)
