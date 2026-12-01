"""API contract models. Field names are snake_case in Python and camelCase on the wire,
matching frontend/src/types.ts exactly. (The pre-existing app/schemas.py is left untouched.)"""
import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints, field_validator
from pydantic.alias_generators import to_camel

from app.domain import ActivityKind, PlatformSource, Role, Source, SourceStatus


class CamelModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)


class CamelInput(BaseModel):
    """Request bodies accept camelCase or snake_case and reject unknown fields."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, extra="forbid")


# ---------- conversations ----------
class MessageOut(CamelModel):
    id: uuid.UUID
    role: Role
    content: str
    timestamp: datetime


class ConversationOut(CamelModel):
    id: uuid.UUID
    title: str
    source: Source
    created_at: datetime
    message_count: int
    summary: str = ""
    tags: list[str] = Field(default_factory=list)
    # Empty in list/overview responses (to avoid loading messages); populated on detail/create.
    messages: list[MessageOut] = Field(default_factory=list)

    @field_validator("summary", mode="before")
    @classmethod
    def _summary_none(cls, v):
        return "" if v is None else v

    @field_validator("tags", mode="before")
    @classmethod
    def _tags_none(cls, v):
        return [] if v is None else v


class MessageCreate(CamelInput):
    role: Role
    content: str = Field(min_length=1)
    timestamp: AwareDatetime | None = None

    @field_validator("content")
    @classmethod
    def _not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("content must not be blank")
        return v


class ConversationCreate(CamelInput):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    source: Source = "manual"
    created_at: AwareDatetime | None = None
    summary: str | None = Field(default=None, max_length=5000)
    tags: list[Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]] = Field(
        default_factory=list, max_length=20
    )
    messages: list[MessageCreate] = Field(default_factory=list, max_length=5000)

    @field_validator("tags")
    @classmethod
    def _dedupe_tags(cls, v: list[str]) -> list[str]:
        return list(dict.fromkeys(v))


# ---------- overview ----------
class OverviewStats(CamelModel):
    conversations: int
    messages: int
    sources_connected: int
    sources_total: int
    memories: int


class DistributionItem(CamelModel):
    source: PlatformSource
    count: int


class ActivityOut(CamelModel):
    id: uuid.UUID
    kind: ActivityKind
    text: str
    at: datetime


class OverviewOut(CamelModel):
    stats: OverviewStats
    recent: list[ConversationOut]
    distribution: list[DistributionItem]
    activity: list[ActivityOut]


# ---------- sources / search / health / import ----------
class SourceOut(CamelModel):
    id: PlatformSource
    status: SourceStatus
    conversations: int
    messages: int
    last_import: datetime | None
    export_hint: str
    file_hint: str


class SearchResultOut(CamelModel):
    id: uuid.UUID  # the matching message
    conversation_id: uuid.UUID
    source: Source
    title: str
    snippet: str
    score: float
    date: datetime
    message_index: int  # 1-based position of the message in its conversation


class HealthOut(CamelModel):
    status: Literal["ok", "degraded"]
    database: Literal["ok", "error"]


class ImportNotImplementedOut(CamelModel):
    status: Literal["not_implemented"] = "not_implemented"
    message: str
    source: PlatformSource
    filename: str
    bytes_received: int
    imported: int = 0


# ---------- identity and tokens ----------
class MeOut(CamelModel):
    user_id: uuid.UUID
    workspace_id: uuid.UUID
    actor: Literal["user", "token"]
    scopes: list[str]
    auth_mode: Literal["local", "token"]


class TokenCreate(CamelInput):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    scopes: list[Literal["memory:read", "memory:write"]] = Field(default_factory=lambda: ["memory:read"], min_length=1)
    expires_in_days: int | None = Field(default=None, ge=1, le=3650)

    @field_validator("scopes")
    @classmethod
    def _dedupe_scopes(cls, v: list[str]) -> list[str]:
        return list(dict.fromkeys(v))


class TokenOut(CamelModel):
    id: uuid.UUID
    name: str
    prefix: str
    scopes: list[str]
    created_at: datetime
    last_used_at: datetime | None
    expires_at: datetime | None
    revoked_at: datetime | None


class TokenCreatedOut(TokenOut):
    token: str  # the only time the plaintext is ever returned
