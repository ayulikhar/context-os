from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import ReadAccess
from app.api.schemas import OverviewOut
from app.db.session import get_db
from app.services import audit
from app.services.overview import build_overview

router = APIRouter(tags=["overview"])


@router.get("/overview", response_model=OverviewOut)
def overview(p: ReadAccess, db: Session = Depends(get_db)):
    """Dashboard statistics for your workspace. `memories` is 0 until embeddings exist."""
    result = build_overview(db, p)
    audit.record_read(db, p, "overview.read")
    return result
