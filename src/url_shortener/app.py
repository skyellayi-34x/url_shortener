from fastapi import FastAPI

from url_shortener.routers import health, metadata, redirect, shorten

app = FastAPI(title="url_shortener", version="0.1.0")

app.include_router(health.router)
app.include_router(shorten.router, tags=["shorten"])
app.include_router(metadata.router)
app.include_router(redirect.router)
