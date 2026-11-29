"""Shared vocabulary. The Literals mirror the frontend's `SourceId`, `SourceStatus` and activity kinds."""
from typing import Literal, get_args

Source = Literal["chatgpt", "claude", "gemini", "manual"]
PlatformSource = Literal["chatgpt", "claude", "gemini"]
Role = Literal["user", "assistant", "system"]
ActivityKind = Literal["import", "index", "search"]
SourceStatus = Literal["imported", "importing", "not_connected", "error"]

SOURCES: tuple[str, ...] = get_args(Source)
PLATFORM_SOURCES: tuple[str, ...] = get_args(PlatformSource)
ROLES: tuple[str, ...] = get_args(Role)
ACTIVITY_KINDS: tuple[str, ...] = get_args(ActivityKind)
