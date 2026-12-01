from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.config import Settings
from app.db.session import get_db
from app.domain import SCOPE_READ, SCOPE_TOKENS, SCOPE_WRITE
from app.security.principal import Principal
from app.security.tokens import parse_bearer
from app.services import identity, tokens

_UNAUTHORIZED = {"WWW-Authenticate": "Bearer"}


def app_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_principal(request: Request, db: Session = Depends(get_db)) -> Principal:
    """Who is calling.

    - An Authorization header, if present, must be a valid bearer token (no silent fallback to anonymous).
    - With no header, 'local' mode runs the request as the built-in local user; 'token' mode refuses it.
    """
    header = request.headers.get("authorization")
    if header is not None:
        token = parse_bearer(header)
        principal = tokens.authenticate(db, token) if token else None
        if principal is None:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid, expired or revoked token", headers=_UNAUTHORIZED)
        return principal
    if request.app.state.settings.auth_mode == "local":
        return identity.ensure_local_principal(db)
    raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Authentication required", headers=_UNAUTHORIZED)


def require_scope(scope: str):
    def dependency(principal: Principal = Depends(get_principal)) -> Principal:
        if not principal.can(scope):
            raise HTTPException(status.HTTP_403_FORBIDDEN, f"This credential lacks the '{scope}' permission")
        return principal

    return dependency


AnyPrincipal = Annotated[Principal, Depends(get_principal)]
ReadAccess = Annotated[Principal, Depends(require_scope(SCOPE_READ))]
WriteAccess = Annotated[Principal, Depends(require_scope(SCOPE_WRITE))]
ManageTokens = Annotated[Principal, Depends(require_scope(SCOPE_TOKENS))]
