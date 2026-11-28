from tests.conftest import make_conversation


def test_overview_empty_database(client):
    body = client.get("/overview").json()
    assert body["stats"] == {"conversations": 0, "messages": 0, "sourcesConnected": 0, "sourcesTotal": 3, "memories": 0}
    assert body["recent"] == [] and body["activity"] == []
    assert body["distribution"] == [
        {"source": "chatgpt", "count": 0}, {"source": "claude", "count": 0}, {"source": "gemini", "count": 0},
    ]


def test_overview_statistics(client):
    make_conversation(client, source="chatgpt")
    make_conversation(client, source="chatgpt", title="Second")
    make_conversation(client, source="claude", title="Third")
    body = client.get("/overview").json()
    assert body["stats"]["conversations"] == 3
    assert body["stats"]["messages"] == 6
    assert body["stats"]["sourcesConnected"] == 2
    assert body["stats"]["memories"] == 0
    assert {d["source"]: d["count"] for d in body["distribution"]} == {"chatgpt": 2, "claude": 1, "gemini": 0}
    assert len(body["recent"]) == 3 and body["recent"][0]["messages"] == []


def test_overview_activity_records_imports_and_searches_not_manual(client):
    make_conversation(client, source="manual", title="Private note")
    assert client.get("/overview").json()["activity"] == []
    make_conversation(client, source="claude", title="From Claude")
    client.get("/search", params={"q": "hnsw"})
    kinds = {a["kind"] for a in client.get("/overview").json()["activity"]}
    assert kinds == {"import", "search"}
    item = client.get("/overview").json()["activity"][0]
    assert set(item) == {"id", "kind", "text", "at"}


def test_sources_empty_database(client):
    body = client.get("/sources").json()
    assert [s["id"] for s in body] == ["chatgpt", "claude", "gemini"]
    assert all(s["status"] == "not_connected" and s["conversations"] == 0 and s["lastImport"] is None for s in body)


def test_sources_statistics(client):
    make_conversation(client, source="chatgpt")
    make_conversation(client, source="chatgpt", title="Again")
    body = {s["id"]: s for s in client.get("/sources").json()}
    assert body["chatgpt"]["status"] == "imported"
    assert body["chatgpt"]["conversations"] == 2 and body["chatgpt"]["messages"] == 4
    assert body["chatgpt"]["lastImport"] is not None
    assert body["claude"]["status"] == "not_connected"
    assert set(body["chatgpt"]) == {"id", "status", "conversations", "messages", "lastImport", "exportHint", "fileHint"}
