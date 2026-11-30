from fastapi import APIRouter, Request

router = APIRouter(tags=["root"])


@router.get("/")
def root(request: Request) -> dict[str, str]:
    """Welcome endpoint, kept from the original app (message and status unchanged)."""
    return {
        "message": "Welcome to ContextOS",
        "status": "running",
        "name": "ContextOS API",
        "version": request.app.version,
        "docs": "/docs",
        "health": "/health",
    }
