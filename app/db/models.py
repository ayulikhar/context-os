"""SQLAlchemy 2.x models.

Vector embeddings are not part of this phase. When pgvector is added, the intended shape is a
separate `message_chunks` table (message_id FK, chunk_index, text, embedding vector(N)) so that
re-chunking or switching embedding models never touches the raw `messages` rows.
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, CheckConstraint, ForeignKey, Index, Integer, String, Text, UniqueConstraint, Uuid, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.types import UTCDateTime
from app.domain import ACTIVITY_KINDS, ROLES, SOURCES

# JSONB on PostgreSQL, plain JSON elsewhere (the SQLite test database).
JSON_LIST = JSON().with_variant(JSONB(), "postgresql")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _in(values: tuple[str, ...]) -> str:
    return ", ".join(f"'{v}'" for v in values)


class Conversation(Base):
    __tablename__ = "conversations"
    __table_args__ = (
        CheckConstraint(f"source IN ({_in(SOURCES)})", name="source_valid"),
        Index("ix_conversations_created_at", "created_at"),
        Index("ix_conversations_source_created_at", "source", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(500))
    source: Mapped[str] = mapped_column(String(16))
    # When the conversation took place (taken from the source export when importing).
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, server_default=func.now())
    # When it was stored in ContextOS. Used for "last import" on /sources.
    imported_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, server_default=func.now())
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    tags: Mapped[list[str]] = mapped_column(JSON_LIST, default=list)

    messages: Mapped[list["Message"]] = relationship(
        back_populates="conversation",
        order_by="Message.position",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class Message(Base):
    __tablename__ = "messages"
    __table_args__ = (
        CheckConstraint(f"role IN ({_in(ROLES)})", name="role_valid"),
        CheckConstraint('"position" >= 0', name="position_non_negative"),
        # Guarantees a stable order and doubles as the index for "messages of a conversation".
        UniqueConstraint("conversation_id", "position", name="uq_messages_conversation_position"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    conversation_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("conversations.id", ondelete="CASCADE"))
    role: Mapped[str] = mapped_column(String(16))
    content: Mapped[str] = mapped_column(Text)
    timestamp: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, server_default=func.now())
    # 0-based order within the conversation.
    position: Mapped[int] = mapped_column(Integer)

    conversation: Mapped[Conversation] = relationship(back_populates="messages")


class ActivityEvent(Base):
    """Real events only: searches that were run and conversations stored from a platform source."""

    __tablename__ = "activity_events"
    __table_args__ = (
        CheckConstraint(f"kind IN ({_in(ACTIVITY_KINDS)})", name="kind_valid"),
        Index("ix_activity_events_created_at", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    kind: Mapped[str] = mapped_column(String(16))
    description: Mapped[str] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, server_default=func.now())
