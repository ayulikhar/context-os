from sqlalchemy.orm import Session

from app.db.models import ActivityEvent
from app.security.principal import Principal


def record(db: Session, p: Principal, kind: str, description: str) -> None:
    """Stage an activity event in the caller's workspace; the caller commits."""
    db.add(ActivityEvent(workspace_id=p.workspace_id, kind=kind, description=description[:500]))
