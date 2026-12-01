"""TEMPORARY lexical search: case-insensitive substring matching on message content.

This is NOT semantic search. It is isolated behind `lexical_search` so that an embedding /
pgvector retriever can replace or be merged with it later without touching the router.
Cost note: `lower(content) LIKE '%term%'` scans the caller's messages; fine for a personal
corpus, replace with PostgreSQL full-text search or pg_trgm if it becomes slow.
"""
import operator
from dataclasses import dataclass
from datetime import datetime
from functools import reduce
import uuid

from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session

from app.db.models import Conversation, Message
from app.security.principal import Principal
from app.services.text import make_snippet, tokenize

CANDIDATE_MULTIPLIER = 10


@dataclass(frozen=True)
class SearchHit:
    message_id: uuid.UUID
    conversation_id: uuid.UUID
    source: str
    title: str
    snippet: str
    score: float  # fraction of distinct query terms found in the message (0..1)
    date: datetime
    message_index: int  # 1-based


def lexical_search(db: Session, p: Principal, query: str, *, limit: int = 20) -> list[SearchHit]:
    terms = tokenize(query)
    if not terms:
        return []
    content = func.lower(Message.content)
    matches = [content.like(f"%{t}%") for t in terms]
    hits = reduce(operator.add, [case((m, 1), else_=0) for m in matches]).label("hits")

    rows = db.execute(
        select(
            Message.id, Message.conversation_id, Message.position, Message.content, Message.timestamp,
            Conversation.title, Conversation.source, hits,
        )
        .join(
            Conversation,
            (Conversation.id == Message.conversation_id) & (Conversation.workspace_id == Message.workspace_id),
        )
        .where(Message.workspace_id == p.workspace_id, or_(*matches))
        .order_by(hits.desc(), Message.timestamp.desc(), Message.id)
        .limit(limit * CANDIDATE_MULTIPLIER)
    ).all()

    results: list[SearchHit] = []
    seen: set[uuid.UUID] = set()
    for r in rows:  # best message per conversation
        if r.conversation_id in seen:
            continue
        seen.add(r.conversation_id)
        results.append(
            SearchHit(
                message_id=r.id, conversation_id=r.conversation_id, source=r.source, title=r.title,
                snippet=make_snippet(r.content, terms), score=round(r.hits / len(terms), 2),
                date=r.timestamp, message_index=r.position + 1,
            )
        )
        if len(results) >= limit:
            break
    return results
