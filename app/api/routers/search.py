import logging

from fastapi import APIRouter, Depends, Query
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.deps import ReadAccess
from app.api.schemas import SearchResultOut
from app.db.session import get_db
from app.services import activity, audit
from app.services.search import lexical_search
from app.services.text import tokenize

router = APIRouter(tags=["search"])
log = logging.getLogger(__name__)


@router.get("/search", response_model=list[SearchResultOut])
def search(
    p: ReadAccess,
    q: str = Query(..., min_length=1, max_length=500),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """TEMPORARY lexical (keyword) search over message content. Not semantic search.
    `score` is the fraction of query terms found in the best-matching message of each conversation."""
    hits = lexical_search(db, p, q, limit=limit)
    if tokenize(q):
        try:  # logging a search must never break the search itself
            activity.record(db, p, "search", f"Searched “{q.strip()[:120]}”")
            audit.record_read(db, p, "search.query", meta={"terms": len(tokenize(q))})
            db.commit()
        except SQLAlchemyError:
            db.rollback()
            log.warning("Could not record search activity", exc_info=True)
    return [
        SearchResultOut(
            id=h.message_id, conversation_id=h.conversation_id, source=h.source, title=h.title,
            snippet=h.snippet, score=h.score, date=h.date, message_index=h.message_index,
        )
        for h in hits
    ]
