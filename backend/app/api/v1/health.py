"""Liveness/readiness probe — no auth required."""

from fastapi import APIRouter
from pydantic import BaseModel

from app import __version__
from app.core.config import get_settings
from app.db.session import check_database

router = APIRouter()


class HealthResponse(BaseModel):
    status: str
    db: str  # "up" | "down" | "unconfigured"
    version: str
    env: str


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        db=check_database(),
        version=__version__,
        env=settings.app_env,
    )
