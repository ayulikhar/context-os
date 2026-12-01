"""Cross-workspace isolation. Every owned resource is exercised from a second workspace and must look absent."""
from sqlalchemy import select

from app.db.models import ApiToken, Conversation, Message
from app.services import tokens as token_service
from tests.conftest import bearer, make_conversation


def _titles(res):
    return [c["title"] for c in res.json()]


def _conv(client, headers, title, term):
    return make_conversation(
        client, headers=headers, title=title,
        messages=[{"role": "user", "content": f"about {term}"}, {"role": "assistant", "content": f"answer about {term}"}],
    )


def test_each_workspace_sees_only_its_own_conversations(client, make_user):
    _, ta = make_user("a@example.com")
    _, tb = make_user("b@example.com")
    _conv(client, bearer(ta), "Alpha", "alphaonly")
    _conv(client, bearer(tb), "Beta", "betaonly")

    assert _titles(client.get("/conversations", headers=bearer(ta))) == ["Alpha"]
    assert _titles(client.get("/conversations", headers=bearer(tb))) == ["Beta"]
    assert client.get("/conversations", headers=bearer(ta)).headers["x-total-count"] == "1"


def test_another_workspaces_conversation_is_reported_as_not_found(client, make_user):
    _, ta = make_user("a@example.com")
    _, tb = make_user("b@example.com")
    alpha = _conv(client, bearer(ta), "Alpha", "alphaonly")
    assert client.get(f"/conversations/{alpha['id']}", headers=bearer(ta)).status_code == 200
    assert client.get(f"/conversations/{alpha['id']}", headers=bearer(tb)).status_code == 404  # not 403: no existence leak


def test_search_never_crosses_workspaces(client, make_user):
    _, ta = make_user("a@example.com")
    _, tb = make_user("b@example.com")
    _conv(client, bearer(ta), "Alpha", "zebrafishterm")
    assert len(client.get("/search", params={"q": "zebrafishterm"}, headers=bearer(ta)).json()) == 1
    assert client.get("/search", params={"q": "zebrafishterm"}, headers=bearer(tb)).json() == []
    assert client.get("/search", params={"q": "zebrafishterm"}).json() == []  # the local workspace, too


def test_overview_and_sources_are_per_workspace(client, make_user):
    _, ta = make_user("a@example.com")
    _, tb = make_user("b@example.com")
    _conv(client, bearer(ta), "Alpha", "alphaonly")
    _conv(client, bearer(ta), "Alpha 2", "alphaonly")

    a = client.get("/overview", headers=bearer(ta)).json()
    b = client.get("/overview", headers=bearer(tb)).json()
    assert a["stats"]["conversations"] == 2 and a["stats"]["messages"] == 4 and a["stats"]["sourcesConnected"] == 1
    assert b["stats"] == {"conversations": 0, "messages": 0, "sourcesConnected": 0, "sourcesTotal": 3, "memories": 0}
    assert b["recent"] == [] and b["activity"] == []

    src_b = {s["id"]: s for s in client.get("/sources", headers=bearer(tb)).json()}
    assert all(s["conversations"] == 0 and s["status"] == "not_connected" for s in src_b.values())
    src_a = {s["id"]: s for s in client.get("/sources", headers=bearer(ta)).json()}
    assert src_a["chatgpt"]["conversations"] == 2 and src_a["chatgpt"]["messages"] == 4


def test_activity_feed_is_per_workspace(client, make_user):
    _, ta = make_user("a@example.com")
    _, tb = make_user("b@example.com")
    _conv(client, bearer(ta), "Alpha", "alphaonly")
    client.get("/search", params={"q": "alphaonly"}, headers=bearer(ta))
    assert {e["kind"] for e in client.get("/overview", headers=bearer(ta)).json()["activity"]} == {"import", "search"}
    assert client.get("/overview", headers=bearer(tb)).json()["activity"] == []


def test_the_local_workspace_is_separate_from_token_workspaces(client, make_user):
    _, ta = make_user("a@example.com")
    _conv(client, None, "Mine (local)", "localonly")
    _conv(client, bearer(ta), "Theirs", "theirsonly")
    assert _titles(client.get("/conversations")) == ["Mine (local)"]
    assert _titles(client.get("/conversations", headers=bearer(ta))) == ["Theirs"]


def test_tokens_are_scoped_to_their_workspace(session_factory, make_user):
    pa, _ = make_user("a@example.com")
    pb, _ = make_user("b@example.com")
    with session_factory() as s:
        a_token = s.scalar(select(ApiToken).where(ApiToken.workspace_id == pa.workspace_id))
        assert a_token.id not in [t.id for t in token_service.list_tokens(s, pb)]
        assert token_service.revoke_token(s, pb, a_token.id) is None  # cannot revoke another workspace's token
        assert a_token.revoked_at is None


def test_stored_messages_carry_their_conversations_workspace(client, session_factory, make_user):
    pa, ta = make_user("a@example.com")
    _conv(client, bearer(ta), "Alpha", "alphaonly")
    with session_factory() as s:
        conv = s.scalar(select(Conversation))
        msgs = list(s.scalars(select(Message)))
    assert conv.workspace_id == pa.workspace_id
    assert len(msgs) == 2 and all(m.workspace_id == conv.workspace_id for m in msgs)
