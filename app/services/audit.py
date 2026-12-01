"""Audit trail: who did or read what. Records access, never message content."""
from sqlalchemy.orm import Session

from app.db.models import AuditLog
from app.security.principal import Principal


def record(
    db: Session,
    p: Principal | None,
    action: str,
    *,
    resource_type: str | None = None,
    resource_id: object | None = None,
    meta: dict | None = None,
) -> None:
    """Stage an audit row; the caller commits. `p=None` means a system action."""
    db.add(
        AuditLog(
            workspace_id=p.workspace_id if p else None,
            actor_type=p.actor if p else "system",
            actor_id=p.actor_id if p else None,
            action=action[:64],
            resource_type=resource_type,
            resource_id=str(resource_id) if resource_id is not None else None,
            meta=meta or {},
        )
    )


def record_read(db: Session, p: Principal, action: str, *, meta: dict | None = None) -> None:
    """Reads are audited only for token callers (external apps such as MCP clients), not for the user's own UI."""
    if p.actor == "token":
        record(db, p, action, meta=meta)
        db.commit()
