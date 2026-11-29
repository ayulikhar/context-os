"""All routes served by the application. Add new routers to ROUTERS; `create_app()` refuses to start if two
handlers share a method and path."""
from fastapi import APIRouter

from app.api.routers import conversations, health, imports, overview, root, search, sources

ROUTERS = (
    root.router, health.router, overview.router, conversations.router,
    sources.router, search.router, imports.router,
)

api_router = APIRouter()
for r in ROUTERS:
    api_router.include_router(r)
