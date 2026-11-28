"""All Phase 1 routes in one router, so an existing FastAPI app can mount them with a single line."""
from fastapi import APIRouter

from app.api.routers import conversations, health, imports, overview, search, sources

api_router = APIRouter()
for r in (health.router, overview.router, conversations.router, sources.router, search.router, imports.router):
    api_router.include_router(r)
