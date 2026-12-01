import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError

from app.api.route_guard import assert_unique_routes, iter_http_routes
from app.api.router import ROUTERS, api_router
from app.config import Settings, get_settings
from app.db.session import build_engine, build_session_factory

log = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    """The one application factory. `app.main` calls it; tests may pass their own Settings."""
    settings = settings or get_settings()
    engine = build_engine(settings)
    if settings.auth_mode == "local":
        log.warning("AUTH_MODE=local: requests without credentials run as the local user. Do not expose this server to a network.")

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        yield
        engine.dispose()

    app = FastAPI(title="ContextOS API", version="0.1.0", lifespan=lifespan)
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = build_session_factory(engine)

    # Local development only: just the configured frontend origins, no credentials.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["*"],
        expose_headers=["X-Total-Count"],
    )

    @app.exception_handler(OperationalError)
    async def db_unavailable(_: Request, exc: OperationalError):
        log.error("Database error: %s", exc)
        return JSONResponse({"detail": "Database unavailable"}, status_code=503)

    if not any(True for _ in iter_http_routes(*ROUTERS)):
        log.warning("Route inspection found no routes; the duplicate-route guard is inactive.")
    assert_unique_routes(*ROUTERS)  # fail at startup rather than let a duplicate route shadow another
    app.include_router(api_router)
    return app
