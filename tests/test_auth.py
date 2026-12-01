"""Authentication, token lifecycle, scopes and the audit trail."""
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.db.models import ApiToken, AuditLog, User
from tests.conftest import bearer, make_conversation


def _audit(session_factory):
    with session_factory() as s:
        return list(s.scalars(select(AuditLog).order_by(AuditLog.created_at)))


# ---------------------------------------------------------------- who is calling
def test_local_mode_runs_unauthenticated_requests_as_the_local_user(client):
    me = client.get("/me").json()
    assert me["actor"] == "user" and me["authMode"] == "local"
    assert set(me["scopes"]) == {"memory:read", "memory:write", "tokens:manage"}
    assert client.get("/me").json()["workspaceId"] == me["workspaceId"]  # stable across requests


def test_token_mode_refuses_anonymous_requests_but_not_health(token_mode_client):
    c = token_mode_client
    for path in ("/conversations", "/overview", "/sources", "/search?q=x", "/me", "/tokens"):
        res = c.get(path)
        assert res.status_code == 401, path
        assert res.headers["www-authenticate"] == "Bearer"
    assert c.post("/conversations", json={"title": "x"}).status_code == 401
    assert c.get("/health").status_code == 200
    assert c.get("/").status_code == 200


def test_a_bad_credential_never_falls_back_to_anonymous(client, token_mode_client):
    for c in (client, token_mode_client):  # even in local mode
        for headers in ({"Authorization": "Bearer ctx_nonsense"}, {"Authorization": "Basic abc"}, {"Authorization": "Bearer"}):
            assert c.get("/conversations", headers=headers).status_code == 401, headers


def test_valid_token_works_and_reports_its_scopes(client, make_user):
    _, tok = make_user("a@example.com")
    me = client.get("/me", headers=bearer(tok)).json()
    assert me["actor"] == "token" and set(me["scopes"]) == {"memory:read", "memory:write"}


# ---------------------------------------------------------------- scopes
def test_read_only_token_can_read_but_not_write_or_manage(client, make_user):
    _, tok = make_user("ro@example.com", scopes=("memory:read",))
    h = bearer(tok)
    assert client.get("/conversations", headers=h).status_code == 200
    assert client.get("/overview", headers=h).status_code == 200
    assert client.get("/search", params={"q": "abc"}, headers=h).status_code == 200
    assert client.post("/conversations", json={"title": "nope"}, headers=h).status_code == 403
    files = {"file": ("c.json", b"[]", "application/json")}
    assert client.post("/import/claude", files=files, headers=h).status_code == 403
    assert client.get("/tokens", headers=h).status_code == 403
    assert client.post("/tokens", json={"name": "x"}, headers=h).status_code == 403


def test_tokens_cannot_manage_tokens_even_with_every_grantable_scope(client, make_user):
    _, tok = make_user("rw@example.com")
    assert client.post("/tokens", json={"name": "child"}, headers=bearer(tok)).status_code == 403


def test_write_token_can_create(client, make_user):
    _, tok = make_user("rw@example.com")
    assert client.post("/conversations", json={"title": "ok"}, headers=bearer(tok)).status_code == 201


# ---------------------------------------------------------------- token lifecycle
def test_create_list_use_and_revoke_a_token(client):
    created = client.post("/tokens", json={"name": "Claude Desktop", "scopes": ["memory:read"]})
    assert created.status_code == 201
    body = created.json()
    assert body["token"].startswith("ctx_") and body["prefix"] == body["token"][:8]
    assert body["scopes"] == ["memory:read"] and body["revokedAt"] is None

    listed = client.get("/tokens").json()
    assert [t["name"] for t in listed] == ["Claude Desktop"]
    assert "token" not in listed[0] and "tokenHash" not in listed[0]  # the plaintext is never shown again

    assert client.get("/conversations", headers=bearer(body["token"])).status_code == 200
    assert client.get("/tokens").json()[0]["lastUsedAt"] is not None

    assert client.delete(f"/tokens/{body['id']}").status_code == 204
    assert client.get("/conversations", headers=bearer(body["token"])).status_code == 401
    assert client.delete(f"/tokens/{body['id']}").status_code == 204  # idempotent
    assert client.get("/tokens").json()[0]["revokedAt"] is not None


def test_revoking_an_unknown_or_malformed_id_is_404(client):
    assert client.delete("/tokens/00000000-0000-0000-0000-000000000000").status_code == 404
    assert client.delete("/tokens/not-a-uuid").status_code == 404


def test_token_creation_is_validated(client):
    assert client.post("/tokens", json={"name": "  "}).status_code == 422
    assert client.post("/tokens", json={"name": "x", "scopes": []}).status_code == 422
    assert client.post("/tokens", json={"name": "x", "scopes": ["tokens:manage"]}).status_code == 422
    assert client.post("/tokens", json={"name": "x", "scopes": ["admin"]}).status_code == 422
    assert client.post("/tokens", json={"name": "x", "expiresInDays": 0}).status_code == 422
    assert client.post("/tokens", json={"name": "x", "surprise": 1}).status_code == 422


def test_only_a_hash_is_stored(client, session_factory):
    plaintext = client.post("/tokens", json={"name": "k"}).json()["token"]
    with session_factory() as s:
        rows = list(s.scalars(select(ApiToken)))
    assert len(rows) == 1
    assert rows[0].token_hash != plaintext and len(rows[0].token_hash) == 64 and plaintext not in rows[0].token_hash


def test_expired_token_is_rejected(client, session_factory):
    body = client.post("/tokens", json={"name": "short", "expiresInDays": 1}).json()
    assert body["expiresAt"] is not None
    assert client.get("/me", headers=bearer(body["token"])).status_code == 200
    with session_factory() as s:
        rec = s.scalar(select(ApiToken))
        rec.expires_at = datetime.now(timezone.utc) - timedelta(hours=1)
        s.commit()
    assert client.get("/me", headers=bearer(body["token"])).status_code == 401


def test_disabled_user_tokens_stop_working(client, session_factory, make_user):
    principal, tok = make_user("gone@example.com")
    assert client.get("/me", headers=bearer(tok)).status_code == 200
    with session_factory() as s:
        s.get(User, principal.user_id).disabled_at = datetime.now(timezone.utc)
        s.commit()
    assert client.get("/me", headers=bearer(tok)).status_code == 401


# ---------------------------------------------------------------- audit trail
def test_token_lifecycle_and_writes_are_audited_without_content(client, session_factory):
    body = client.post("/tokens", json={"name": "audit me", "scopes": ["memory:read", "memory:write"]}).json()
    make_conversation(client, headers=bearer(body["token"]), title="Sensitive title")
    client.delete(f"/tokens/{body['id']}")
    rows = _audit(session_factory)
    assert [r.action for r in rows] == ["token.create", "conversation.create", "token.revoke"]
    assert rows[1].actor_type == "token" and rows[0].actor_type == "user"
    assert all("Sensitive" not in str(r.meta) for r in rows)  # access is recorded, content is not


def test_reads_are_audited_for_tokens_only(client, session_factory):
    own = len(_audit(session_factory))
    client.get("/conversations")
    client.get("/overview")
    assert len(_audit(session_factory)) == own  # the user's own UI is not audited per read

    tok = client.post("/tokens", json={"name": "reader", "scopes": ["memory:read"]}).json()["token"]
    before = len(_audit(session_factory))
    client.get("/conversations", headers=bearer(tok))
    client.get("/search", params={"q": "anything"}, headers=bearer(tok))
    actions = [r.action for r in _audit(session_factory)[before:]]
    assert actions == ["conversations.list", "search.query"]
    assert all(r.actor_type == "token" for r in _audit(session_factory)[before:])

