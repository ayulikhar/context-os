"""Who is making a request, and what they may do. Pure Python: no framework or database imports."""
import uuid
from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class Principal:
    """Passed into every service call. Services scope all data access by `workspace_id`."""

    user_id: uuid.UUID
    workspace_id: uuid.UUID
    scopes: frozenset[str]
    actor: Literal["user", "token"] = "user"
    token_id: uuid.UUID | None = None

    def can(self, scope: str) -> bool:
        return scope in self.scopes

    @property
    def actor_id(self) -> str:
        """Identifier recorded in the audit log: the token for token requests, otherwise the user."""
        return str(self.token_id if self.actor == "token" and self.token_id else self.user_id)
