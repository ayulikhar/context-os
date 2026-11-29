from collections.abc import Sequence

from app.api.schemas import ConversationOut, MessageOut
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
