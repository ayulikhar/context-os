"""Shared vocabulary. The Literals mirror the frontend's `SourceId`, `SourceStatus` and activity kinds."""
from typing import Literal, get_args

Source = Literal["chatgpt", "claude", "gemini", "manual"]
PlatformSource = Literal["chatgpt", "claude", "gemini"]
Role = Literal["user", "assistant", "system"]
ActivityKind = Literal["import", "index", "search"]
SourceStatus = Literal["imported", "importing", "not_connected", "error"]
ActorType = Literal["user", "token", "system"]
WorkspaceKind = Literal["personal", "team"]
MemberRole = Literal["owner", "member", "viewer"]
AuthMode = Literal["local", "token"]

# Permissions. A web/local user holds all of them; an API token holds only what it was created with.
SCOPE_READ = "memory:read"
SCOPE_WRITE = "memory:write"
SCOPE_TOKENS = "tokens:manage"
ALL_SCOPES: tuple[str, ...] = (SCOPE_READ, SCOPE_WRITE, SCOPE_TOKENS)
TOKEN_GRANTABLE_SCOPES: tuple[str, ...] = (SCOPE_READ, SCOPE_WRITE)  # tokens can never manage tokens

SOURCES: tuple[str, ...] = get_args(Source)
PLATFORM_SOURCES: tuple[str, ...] = get_args(PlatformSource)
ROLES: tuple[str, ...] = get_args(Role)
ACTIVITY_KINDS: tuple[str, ...] = get_args(ActivityKind)
ACTOR_TYPES: tuple[str, ...] = get_args(ActorType)
WORKSPACE_KINDS: tuple[str, ...] = get_args(WorkspaceKind)
MEMBER_ROLES: tuple[str, ...] = get_args(MemberRole)
