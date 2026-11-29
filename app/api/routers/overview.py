from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.schemas import OverviewOut
from app.db.session import get_db
from app.services.overview import build_overview

router = APIRouter(tags=["overview"])


@router.get("/overview", response_model=OverviewOut)
def overview(db: Session = Depends(get_db)):
    """Dashboard statistics. `memories` is 0 until embeddings exist."""
    return build_overview(db)
