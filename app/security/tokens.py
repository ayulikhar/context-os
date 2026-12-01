"""API token primitives. Pure Python.

Tokens are long random strings, so a plain SHA-256 is enough for storage (there is nothing to brute-force,
unlike a human password). Only the hash and a short display prefix are ever stored.
"""
import hashlib
import secrets

TOKEN_PREFIX = "ctx_"


def new_token() -> str:
    return TOKEN_PREFIX + secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def display_prefix(token: str) -> str:
    """Safe to show in a list so a user can tell tokens apart, e.g. 'ctx_a1B2'."""
    return token[: len(TOKEN_PREFIX) + 4]


def parse_bearer(header: str | None) -> str | None:
    """Extract the token from an 'Authorization: Bearer <token>' header, or None if it is not one."""
    if not header:
        return None
    parts = header.split(None, 1)
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1].strip() or None
    return None
