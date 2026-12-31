"""FastAPI entry point."""
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse

from app.api.routers import analytics, assistant, goals, health, history
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.core.security import load_or_create_token
from app.services import AppError

logger = logging.getLogger("browsewise")


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)
    load_or_create_token(settings.data_dir)

    app = FastAPI(title="BrowseWise AI", version="1.0.0")
    # Rejects requests whose Host header is not local (blocks DNS rebinding).
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    @app.exception_handler(AppError)
    async def app_error(_: Request, exc: AppError):
        return JSONResponse({"detail": str(exc)}, status_code=exc.status)

    @app.exception_handler(Exception)
    async def unexpected(request: Request, exc: Exception):
        # Log the type only: messages could contain URLs or titles.
        logger.error("Unhandled %s on %s", type(exc).__name__, request.url.path)
        return JSONResponse({"detail": "Internal error. See the server log."}, status_code=500)

    for module in (health, history, analytics, assistant, goals):
        app.include_router(module.router)
    return app


app = create_app()
