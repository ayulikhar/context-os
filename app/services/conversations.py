import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.schemas import ConversationCreate
from app.db.models import Conversation, Message, utcnow
from app.domain import SOURCES
from app.services import activity

_SOURCE_LABEL = {"chatgpt": "ChatGPT", "claude": "Claude", "gemini": "Gemini"}


def _message_count():
    return (
        select(func.count(Message.id))
        .where(Message.conversation_id == Conversation.id)
        .correlate(Conversation)
        .scalar_subquery()
        .label("message_count")
    )


def list_conversations(
    db: Session, *, limit: int, offset: int, source: str | None = None
) -> tuple[list[tuple[Conversation, int]], int]:
    """Newest first. Returns (page of (conversation, message_count), total matching)."""
    stmt = select(Conversation, _message_count())
    total_stmt = select(func.count(Conversation.id))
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
    db: Session, conversation_id: uuid.UUID, *, message_limit: int, message_offset: int
) -> tuple[Conversation, int, list[Message]] | None:
    row = db.execute(select(Conversation, _message_count()).where(Conversation.id == conversation_id)).first()
    if row is None:
        return None
    messages = db.scalars(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.position)
        .offset(message_offset)
        .limit(message_limit)
    ).all()
    return row[0], row[1], list(messages)


def create_conversation(db: Session, payload: ConversationCreate) -> tuple[Conversation, int]:
    assert payload.source in SOURCES
    now = utcnow()
    created_at = payload.created_at or now
    conv = Conversation(
        title=payload.title,
        source=payload.source,
        created_at=created_at,
        imported_at=now,
        summary=payload.summary,
        tags=payload.tags,
    )
    for position, m in enumerate(payload.messages):
        conv.messages.append(
            Message(role=m.role, content=m.content, timestamp=m.timestamp or created_at, position=position)
        )
    db.add(conv)
    if payload.source != "manual":
        activity.record(db, "import", f"Stored conversation “{payload.title}” from {_SOURCE_LABEL[payload.source]}")
    db.commit()
    return conv, len(conv.messages)
