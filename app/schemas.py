from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field


class Message(BaseModel):
    role: Literal["user", "assistant", "system"]
    content: str = Field(min_length=1)


class ConversationCreate(BaseModel):
    title: str = Field(min_length=1)
    source: Literal["chatgpt", "claude", "gemini", "manual"]
    messages: list[Message] = Field(min_length=1)


class ConversationRecord(ConversationCreate):
    id: str
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )