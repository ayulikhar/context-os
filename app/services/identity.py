"""Users and workspaces. `ensure_local_principal` backs the single-user development mode."""
import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import User, Workspace, WorkspaceMember
from app.domain import ALL_SCOPES
from app.security.principal import Principal

LOCAL_EMAIL = "local@contextos.invalid"  # reserved TLD: can never be a real address
USER_SCOPES = frozenset(ALL_SCOPES)


def create_user_with_workspace(db: Session, email: str, display_name: str) -> Principal:
    """Create a user, their personal workspace and the owner membership. The caller commits."""
    user_id, workspace_id = uuid.uuid4(), uuid.uuid4()
    db.add(User(id=user_id, email=email.strip().lower(), display_name=display_name))
    db.add(Workspace(id=workspace_id, name="Personal", kind="personal", owner_user_id=user_id))
    db.add(WorkspaceMember(workspace_id=workspace_id, user_id=user_id, role="owner"))
    db.flush()
    return Principal(user_id=user_id, workspace_id=workspace_id, scopes=USER_SCOPES, actor="user")


def _find_local(db: Session) -> Principal | None:
    row = db.execute(
        select(User.id, Workspace.id)
        .join(Workspace, Workspace.owner_user_id == User.id)
        .where(User.email == LOCAL_EMAIL, Workspace.kind == "personal")
        .order_by(Workspace.created_at)
    ).first()
    if row is None:
        return None
    return Principal(user_id=row[0], workspace_id=row[1], scopes=USER_SCOPES, actor="user")


def ensure_local_principal(db: Session) -> Principal:
    """The built-in local user. Migration 0002 creates it; this also covers databases built another way."""
    found = _find_local(db)
    if found:
        return found
    try:
        principal = create_user_with_workspace(db, LOCAL_EMAIL, "Local user")
        db.commit()
        return principal
    except IntegrityError:  # two first requests raced; the other one won
        db.rollback()
        found = _find_local(db)
        if found is None:
            raise
        return found
