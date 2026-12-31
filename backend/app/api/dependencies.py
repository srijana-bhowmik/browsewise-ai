"""Reusable FastAPI dependencies."""
from datetime import date
from functools import lru_cache

from fastapi import Depends, Header, HTTPException, Query, status

from app.core.config import Settings, get_settings
from app.core.security import load_or_create_token, token_matches
from app.services import BrowseService


def require_token(
    x_api_token: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
) -> None:
    if not token_matches(x_api_token, load_or_create_token(settings.data_dir)):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing or invalid API token")


@lru_cache
def get_service() -> BrowseService:
    return BrowseService(get_settings())


def date_range(start: date | None = Query(None), end: date | None = Query(None)) -> dict:
    if start and end and start > end:
        raise HTTPException(422, "start must not be after end")
    return {"start": start, "end": end}
