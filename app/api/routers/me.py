from fastapi import APIRouter, Request

from app.api.deps import AnyPrincipal
from app.api.schemas import MeOut

router = APIRouter(tags=["identity"])


@router.get("/me", response_model=MeOut)
def me(request: Request, p: AnyPrincipal):
    """Who the server thinks you are, and what you may do."""
    return MeOut(
        user_id=p.user_id, workspace_id=p.workspace_id, actor=p.actor, scopes=sorted(p.scopes),
        auth_mode=request.app.state.settings.auth_mode,
    )
