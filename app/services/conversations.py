import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.schemas import ConversationCreate
from app.db.models import Conversation, Message, utcnow
from app.security.principal import Principal
from app.services import activity, audit

_SOURCE_LABEL = {"chatgpt": "ChatGPT", "claude": "Claude", "gemini": "Gemini"}


def _message_count():
    return (
        select(func.count(Message.id))
        .where(Message.conversation_id == Conversation.id, Message.workspace_id == Conversation.workspace_id)
        .correlate(Conversation)
        .scalar_subquery()
        .label("message_count")
    )


def list_conversations(
    db: Session, p: Principal, *, limit: int, offset: int, source: str | None = None
) -> tuple[list[tuple[Conversation, int]], int]:
    """Newest first, within the caller's workspace. Returns (page of (conversation, message_count), total)."""
    mine = Conversation.workspace_id == p.workspace_id
    stmt = select(Conversation, _message_count()).where(mine)
    total_stmt = select(func.count(Conversation.id)).where(mine)
    if source:
        stmt = stmt.where(Conversation.source == source)
        total_stmt = total_stmt.where(Conversation.source == source)
    rows = db.execute(
        stmt.order_by(Conversation.created_at.desc(), Conversation.id).limit(limit).offset(offset)
    ).all()
    return [(r[0], r[1]) for r in rows], db.scalar(total_stmt) or 0


def parse_id(raw: str) -> uuid.UUID | None:
    try:
        return uuid.UUID(raw)
    except ValueError:
        return None


def get_conversation(
    db: Session, p: Principal, conversation_id: uuid.UUID, *, message_limit: int, message_offset: int
) -> tuple[Conversation, int, list[Message]] | None:
    """None if the conversation does not exist *in the caller's workspace* (another workspace's id looks the same)."""
    row = db.execute(
        select(Conversation, _message_count()).where(
            Conversation.id == conversation_id, Conversation.workspace_id == p.workspace_id
        )
    ).first()
    if row is None:
        return None
    messages = db.scalars(
        select(Message)
        .where(Message.conversation_id == conversation_id, Message.workspace_id == p.workspace_id)
        .order_by(Message.position)
        .offset(message_offset)
        .limit(message_limit)
    ).all()
    return row[0], row[1], list(messages)


def create_conversation(db: Session, p: Principal, payload: ConversationCreate) -> tuple[Conversation, int]:
    now = utcnow()
    created_at = payload.created_at or now
    conv = Conversation(
        workspace_id=p.workspace_id,
        title=payload.title,
        source=payload.source,
        created_at=created_at,
        imported_at=now,
        summary=payload.summary,
        tags=payload.tags,
    )
    for position, m in enumerate(payload.messages):
        # workspace_id and conversation_id are filled from the parent through the composite foreign key
        conv.messages.append(
            Message(role=m.role, content=m.content, timestamp=m.timestamp or created_at, position=position)
        )
    db.add(conv)
    db.flush()  # assigns conv.id for the audit record
    if payload.source != "manual":
        activity.record(db, p, "import", f"Stored conversation “{payload.title}” from {_SOURCE_LABEL[payload.source]}")
    audit.record(
        db, p, "conversation.create", resource_type="conversation", resource_id=conv.id,
        meta={"source": payload.source, "messages": len(payload.messages)},
    )
    db.commit()
    return conv, len(conv.messages)
