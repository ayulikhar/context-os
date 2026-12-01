from collections.abc import Sequence

from app.api.schemas import ConversationOut, MessageOut, TokenOut
from app.db.models import Conversation, Message


def conversation_summary(conv: Conversation, message_count: int) -> ConversationOut:
    return ConversationOut(
        id=conv.id, title=conv.title, source=conv.source, created_at=conv.created_at,
        message_count=message_count, summary=conv.summary, tags=conv.tags, messages=[],
    )


def conversation_detail(conv: Conversation, message_count: int, messages: Sequence[Message]) -> ConversationOut:
    out = conversation_summary(conv, message_count)
    out.messages = [MessageOut.model_validate(m) for m in messages]
    return out


def token_out(record) -> "TokenOut":
    return TokenOut(
        id=record.id, name=record.name, prefix=record.token_prefix, scopes=list(record.scopes or []),
        created_at=record.created_at, last_used_at=record.last_used_at, expires_at=record.expires_at,
        revoked_at=record.revoked_at,
    )
