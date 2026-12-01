"""Unit tests for app.security (standard library only)."""
import dataclasses
import uuid

from app.security.principal import Principal
from app.security.tokens import TOKEN_PREFIX, display_prefix, hash_token, new_token, parse_bearer


def test_new_tokens_are_prefixed_long_and_unique():
    tokens = {new_token() for _ in range(200)}
    assert len(tokens) == 200
    assert all(t.startswith(TOKEN_PREFIX) and len(t) >= 40 for t in tokens)


def test_hash_is_deterministic_hex_and_not_the_token():
    t = new_token()
    assert hash_token(t) == hash_token(t)
    assert len(hash_token(t)) == 64 and int(hash_token(t), 16) >= 0
    assert t not in hash_token(t)
    assert hash_token(t) != hash_token(t + "x")


def test_display_prefix_reveals_little():
    t = new_token()
    assert display_prefix(t) == t[:8] and len(display_prefix(t)) == 8
    assert display_prefix(t) != t


def test_parse_bearer():
    assert parse_bearer("Bearer abc") == "abc"
    assert parse_bearer("bearer   abc  ") == "abc"
    assert parse_bearer("BEARER abc") == "abc"
    for bad in (None, "", "Bearer", "Bearer   ", "Basic abc", "abc", "Token abc"):
        assert parse_bearer(bad) is None, bad


def test_principal_scopes_and_actor_id():
    uid, wid, tid = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    user = Principal(uid, wid, frozenset({"memory:read"}))
    assert user.can("memory:read") and not user.can("memory:write")
    assert user.actor == "user" and user.actor_id == str(uid)
    tok = Principal(uid, wid, frozenset(), "token", tid)
    assert tok.actor_id == str(tid)


def test_principal_is_immutable():
    p = Principal(uuid.uuid4(), uuid.uuid4(), frozenset())
    try:
        p.workspace_id = uuid.uuid4()  # type: ignore[misc]
    except dataclasses.FrozenInstanceError:
        return
    raise AssertionError("Principal must be frozen")
