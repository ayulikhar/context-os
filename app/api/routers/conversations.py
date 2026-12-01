from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import ReadAccess, WriteAccess
from app.api.mappers import conversation_detail, conversation_summary
from app.api.schemas import ConversationCreate, ConversationOut
from app.db.session import get_db
from app.domain import Source
from app.services import audit
from app.services import conversations as svc

router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.get("", response_model=list[ConversationOut])
def list_conversations(
    response: Response,
    p: ReadAccess,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    source: Source | None = None,
    db: Session = Depends(get_db),
):
    """Newest first, within your workspace. Returns a plain array (what the frontend expects); the total is in the
    `X-Total-Count` header. `messages` is empty here: fetch a conversation to read its messages."""
    rows, total = svc.list_conversations(db, p, limit=limit, offset=offset, source=source)
    response.headers["X-Total-Count"] = str(total)
    audit.record_read(db, p, "conversations.list", meta={"limit": limit, "offset": offset, "source": source})
    return [conversation_summary(c, n) for c, n in rows]


@router.get("/{conversation_id}", response_model=ConversationOut)
def get_conversation(
    conversation_id: str,
    p: ReadAccess,
    message_limit: int = Query(500, ge=1, le=5000),
    message_offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    """Conversation with messages in order. `messageCount` is the full count even when the
    page of `messages` is shorter than it. Another workspace's conversation is reported as 404."""
    parsed = svc.parse_id(conversation_id)
    found = (
        svc.get_conversation(db, p, parsed, message_limit=message_limit, message_offset=message_offset) if parsed else None
    )
    if found is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Conversation not found")
    conv, count, messages = found
    audit.record_read(db, p, "conversation.read", meta={"conversation_id": str(conv.id)})
    return conversation_detail(conv, count, messages)


@router.post("", response_model=ConversationOut, status_code=status.HTTP_201_CREATED)
def create_conversation(payload: ConversationCreate, p: WriteAccess, db: Session = Depends(get_db)):
    conv, count = svc.create_conversation(db, p, payload)
    return conversation_detail(conv, count, conv.messages)
