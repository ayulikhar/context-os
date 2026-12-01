from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.mappers import conversation_summary
from app.api.schemas import ActivityOut, DistributionItem, OverviewOut, OverviewStats
from app.db.models import ActivityEvent, Conversation, Message
from app.domain import PLATFORM_SOURCES
from app.security.principal import Principal
from app.services.conversations import list_conversations


def build_overview(db: Session, p: Principal) -> OverviewOut:
    ws = p.workspace_id
    total_conversations = db.scalar(select(func.count(Conversation.id)).where(Conversation.workspace_id == ws)) or 0
    total_messages = db.scalar(select(func.count(Message.id)).where(Message.workspace_id == ws)) or 0
    per_source = {
        r[0]: r[1]
        for r in db.execute(
            select(Conversation.source, func.count(Conversation.id))
            .where(Conversation.workspace_id == ws)
            .group_by(Conversation.source)
        )
    }
    recent, _ = list_conversations(db, p, limit=5, offset=0)
    events = db.scalars(
        select(ActivityEvent).where(ActivityEvent.workspace_id == ws).order_by(ActivityEvent.created_at.desc()).limit(10)
    ).all()

    return OverviewOut(
        stats=OverviewStats(
            conversations=total_conversations,
            messages=total_messages,
            sources_connected=sum(1 for s in PLATFORM_SOURCES if per_source.get(s, 0) > 0),
            sources_total=len(PLATFORM_SOURCES),
            memories=0,  # nothing is embedded or indexed yet
        ),
        recent=[conversation_summary(c, n) for c, n in recent],
        distribution=[DistributionItem(source=s, count=per_source.get(s, 0)) for s in PLATFORM_SOURCES],
        activity=[ActivityOut(id=e.id, kind=e.kind, text=e.description, at=e.created_at) for e in events],
    )
