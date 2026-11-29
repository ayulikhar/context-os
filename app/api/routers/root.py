from fastapi import APIRouter, Request

router = APIRouter(tags=["root"])


@router.get("/")
def root(request: Request) -> dict[str, str]:
    """Welcome endpoint, kept from the original app. If your old `/` returned different text or keys,
    paste them here (this is the only place the root route is defined)."""
    return {
        "name": "ContextOS API",
        "message": "Welcome to ContextOS",
        "version": request.app.version,
        "docs": "/docs",
        "health": "/health",
    }
