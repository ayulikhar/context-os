from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.api.deps import ManageTokens
from app.api.mappers import token_out
from app.api.schemas import TokenCreate, TokenCreatedOut, TokenOut
from app.db.session import get_db
from app.services import audit
from app.services import conversations as conversation_service
from app.services import tokens as svc

router = APIRouter(prefix="/tokens", tags=["tokens"])


@router.post("", response_model=TokenCreatedOut, status_code=status.HTTP_201_CREATED)
def create_token(payload: TokenCreate, p: ManageTokens, db: Session = Depends(get_db)):
    """Create a personal access token. **The plaintext is returned once and cannot be retrieved again.**
    Tokens can be read-only (`memory:read`) and can never manage other tokens."""
    expires_at = datetime.now(timezone.utc) + timedelta(days=payload.expires_in_days) if payload.expires_in_days else None
    created = svc.create_token(db, p, name=payload.name, scopes=payload.scopes, expires_at=expires_at)
    audit.record(
        db, p, "token.create", resource_type="api_token", resource_id=created.record.id,
        meta={"name": payload.name, "scopes": payload.scopes, "expires_at": expires_at.isoformat() if expires_at else None},
    )
    db.commit()
    return TokenCreatedOut(**token_out(created.record).model_dump(), token=created.plaintext)


@router.get("", response_model=list[TokenOut])
def list_tokens(p: ManageTokens, db: Session = Depends(get_db)):
    return [token_out(t) for t in svc.list_tokens(db, p)]


@router.delete("/{token_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_token(token_id: str, p: ManageTokens, db: Session = Depends(get_db)):
    parsed = conversation_service.parse_id(token_id)
    record = svc.revoke_token(db, p, parsed) if parsed else None
    if record is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Token not found")
    audit.record(db, p, "token.revoke", resource_type="api_token", resource_id=record.id)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
