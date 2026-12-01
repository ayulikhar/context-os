from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.schemas import SourceOut
from app.db.models import Conversation, Message
from app.domain import PLATFORM_SOURCES
from app.security.principal import Principal

# Static guidance shown on the Sources page. Verify against each vendor's current export UI.
HINTS = {
    "chatgpt": ("Settings, Data controls, Export data", "conversations.json inside the export .zip"),
    "claude": ("Settings, Privacy, Export data", "conversations.json inside the export .zip"),
    "gemini": ("Google Takeout, select “My Activity” and Gemini Apps", "MyActivity.json from the Takeout archive"),
}


def get_source_stats(db: Session, p: Principal) -> list[SourceOut]:
    convs = {
        r[0]: (r[1], r[2])
        for r in db.execute(
            select(Conversation.source, func.count(Conversation.id), func.max(Conversation.imported_at))
            .where(Conversation.workspace_id == p.workspace_id)
            .group_by(Conversation.source)
        )
    }
    msgs = {
        r[0]: r[1]
        for r in db.execute(
            select(Conversation.source, func.count(Message.id))
            .join(
                Message,
                (Message.conversation_id == Conversation.id) & (Message.workspace_id == Conversation.workspace_id),
            )
            .where(Conversation.workspace_id == p.workspace_id)
            .group_by(Conversation.source)
        )
    }
    out: list[SourceOut] = []
    for s in PLATFORM_SOURCES:
        count, last = convs.get(s, (0, None))
        export_hint, file_hint = HINTS[s]
        out.append(
            SourceOut(
                id=s,
                # 'importing' and 'error' need import jobs, which arrive with the Phase 2 importers.
                status="imported" if count > 0 else "not_connected",
                conversations=count,
                messages=msgs.get(s, 0),
                last_import=last,
                export_hint=export_hint,
                file_hint=file_hint,
            )
        )
    return out
