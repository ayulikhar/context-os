from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.schemas import SourceOut
from app.db.session import get_db
from app.services.sources import get_source_stats

router = APIRouter(tags=["sources"])


@router.get("/sources", response_model=list[SourceOut])
def list_sources(db: Session = Depends(get_db)):
    """One entry per platform (chatgpt, claude, gemini). 'manual' conversations are not a source card."""
    return get_source_stats(db)
