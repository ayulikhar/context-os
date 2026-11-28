from datetime import datetime

from tests.conftest import make_conversation


def test_create_conversation_returns_frontend_shape(client):
    body = make_conversation(client)
    assert set(body) == {"id", "title", "source", "createdAt", "messageCount", "summary", "tags", "messages"}
    assert body["source"] == "chatgpt"
    assert body["messageCount"] == 2
    assert body["tags"] == ["postgres"]
    assert [m["role"] for m in body["messages"]] == ["user", "assistant"]
    assert set(body["messages"][0]) == {"id", "role", "content", "timestamp"}
    assert datetime.fromisoformat(body["createdAt"]).tzinfo is not None
    assert datetime.fromisoformat(body["messages"][0]["timestamp"]).tzinfo is not None


def test_create_defaults_and_summary_is_string(client):
    res = client.post("/conversations", json={"title": "Bare"})
    assert res.status_code == 201
    body = res.json()
    assert body["source"] == "manual" and body["summary"] == "" and body["tags"] == [] and body["messageCount"] == 0


def test_create_accepts_camel_case_dates(client):
    res = client.post("/conversations", json={"title": "Dated", "createdAt": "2025-03-01T10:00:00Z"})
    assert res.status_code == 201
    assert res.json()["createdAt"].startswith("2025-03-01T10:00:00")


def test_create_validation(client):
    assert client.post("/conversations", json={"title": "  "}).status_code == 422
    assert client.post("/conversations", json={"title": "x", "source": "bard"}).status_code == 422
    assert client.post("/conversations", json={"title": "x", "createdAt": "2025-03-01T10:00:00"}).status_code == 422  # naive
    assert client.post("/conversations", json={"title": "x", "messages": [{"role": "bot", "content": "hi"}]}).status_code == 422
    assert client.post("/conversations", json={"title": "x", "surprise": 1}).status_code == 422


def test_list_conversations_empty(client):
    res = client.get("/conversations")
    assert res.status_code == 200 and res.json() == []
    assert res.headers["x-total-count"] == "0"


def test_list_newest_first_without_messages_and_paginates(client):
    make_conversation(client, title="Old", createdAt="2025-01-01T00:00:00Z")
    make_conversation(client, title="New", createdAt="2025-06-01T00:00:00Z")
    make_conversation(client, title="Mid", createdAt="2025-03-01T00:00:00Z", source="claude")

    res = client.get("/conversations")
    assert [c["title"] for c in res.json()] == ["New", "Mid", "Old"]
    assert all(c["messages"] == [] and c["messageCount"] == 2 for c in res.json())
    assert res.headers["x-total-count"] == "3"

    page = client.get("/conversations", params={"limit": 1, "offset": 1})
    assert [c["title"] for c in page.json()] == ["Mid"]
    assert page.headers["x-total-count"] == "3"

    only_claude = client.get("/conversations", params={"source": "claude"})
    assert [c["title"] for c in only_claude.json()] == ["Mid"]
    assert client.get("/conversations", params={"limit": 0}).status_code == 422


def test_get_conversation_with_ordered_messages(client):
    created = make_conversation(client)
    res = client.get(f"/conversations/{created['id']}")
    assert res.status_code == 200
    body = res.json()
    assert body["id"] == created["id"]
    assert [m["content"][:5] for m in body["messages"]] == ["Which", "HNSW "]


def test_get_conversation_message_paging_keeps_full_count(client):
    msgs = [{"role": "user", "content": f"m{i}"} for i in range(5)]
    created = make_conversation(client, messages=msgs)
    body = client.get(f"/conversations/{created['id']}", params={"message_limit": 2, "message_offset": 1}).json()
    assert body["messageCount"] == 5
    assert [m["content"] for m in body["messages"]] == ["m1", "m2"]


def test_get_missing_or_malformed_id_is_404(client):
    assert client.get("/conversations/00000000-0000-0000-0000-000000000000").status_code == 404
    assert client.get("/conversations/not-a-uuid").status_code == 404
