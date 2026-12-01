"""API token lifecycle. Every query is scoped to the caller's workspace."""
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import ApiToken, User
from app.domain import TOKEN_GRANTABLE_SCOPES
from app.security.principal import Principal
from app.security.tokens import display_prefix, hash_token, new_token

LAST_USED_RESOLUTION = timedelta(seconds=60)  # avoid a write on every request


@dataclass
class NewToken:
    record: ApiToken
    plaintext: str  # shown to the user once and never stored


def create_token(
    db: Session, p: Principal, *, name: str, scopes: list[str], expires_at: datetime | None = None
) -> NewToken:
    invalid = set(scopes) - set(TOKEN_GRANTABLE_SCOPES)
    if invalid:
        raise ValueError(f"Scopes not grantable to tokens: {sorted(invalid)}")
    plaintext = new_token()
    record = ApiToken(
        workspace_id=p.workspace_id,
        user_id=p.user_id,
        name=name,
        token_hash=hash_token(plaintext),
        token_prefix=display_prefix(plaintext),
        scopes=sorted(set(scopes)),
        expires_at=expires_at,
    )
    db.add(record)
    db.flush()
    return NewToken(record, plaintext)


def list_tokens(db: Session, p: Principal) -> list[ApiToken]:
    return list(
        db.scalars(
            select(ApiToken).where(ApiToken.workspace_id == p.workspace_id).order_by(ApiToken.created_at.desc(), ApiToken.id)
        )
    )


def revoke_token(db: Session, p: Principal, token_id: uuid.UUID) -> ApiToken | None:
    """Idempotent. Returns None if the token does not exist in the caller's workspace."""
    record = db.scalar(select(ApiToken).where(ApiToken.id == token_id, ApiToken.workspace_id == p.workspace_id))
    if record is None:
        return None
    if record.revoked_at is None:
        record.revoked_at = datetime.now(timezone.utc)
        db.flush()
    return record


def authenticate(db: Session, plaintext: str, now: datetime | None = None) -> Principal | None:
    """Resolve a bearer token to a Principal, or None if it is unknown, revoked, expired or its user is disabled."""
    now = now or datetime.now(timezone.utc)
    row = db.execute(
        select(ApiToken, User.disabled_at).join(User, User.id == ApiToken.user_id).where(ApiToken.token_hash == hash_token(plaintext))
    ).first()
    if row is None:
        return None
    record, user_disabled_at = row
    if record.revoked_at is not None or user_disabled_at is not None:
        return None
    if record.expires_at is not None and record.expires_at <= now:
        return None
    if record.last_used_at is None or now - record.last_used_at > LAST_USED_RESOLUTION:
        record.last_used_at = now
        db.commit()
    return Principal(
        user_id=record.user_id,
        workspace_id=record.workspace_id,
        scopes=frozenset(record.scopes or []) & frozenset(TOKEN_GRANTABLE_SCOPES),  # never more than grantable
        actor="token",
        token_id=record.id,
    )
