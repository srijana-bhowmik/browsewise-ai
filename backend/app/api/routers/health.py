from fastapi import APIRouter, Depends

from app.api.dependencies import require_token
from app.api.schemas.health import HealthResponse
from app.core.config import Settings, get_settings

router = APIRouter(prefix="/api/health", tags=["health"])


@router.get("", response_model=HealthResponse)
def health(settings: Settings = Depends(get_settings)) -> HealthResponse:
    return HealthResponse(status="ok", version="1.0.0", llm_provider=settings.llm_provider)


@router.get("/auth", dependencies=[Depends(require_token)])
def auth_check() -> dict[str, bool]:
    return {"authenticated": True}
