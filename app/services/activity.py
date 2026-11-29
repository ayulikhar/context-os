from sqlalchemy.orm import Session

from app.db.models import ActivityEvent


def record(db: Session, kind: str, description: str) -> None:
    """Stage an activity event; the caller commits."""
    db.add(ActivityEvent(kind=kind, description=description[:500]))
