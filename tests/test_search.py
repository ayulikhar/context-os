from tests.conftest import make_conversation

KEYS = {"id", "conversationId", "source", "title", "snippet", "score", "date", "messageIndex"}


def test_search_empty_database(client):
    res = client.get("/search", params={"q": "anything"})
    assert res.status_code == 200 and res.json() == []


def test_search_requires_q(client):
    assert client.get("/search").status_code == 422
    assert client.get("/search", params={"q": ""}).status_code == 422


def test_search_blank_terms_return_empty(client):
    make_conversation(client)
    assert client.get("/search", params={"q": "?!"}).json() == []


def test_search_finds_message_with_snippet_and_reference(client):
    created = make_conversation(client)
    res = client.get("/search", params={"q": "HNSW"})
    assert res.status_code == 200
    [hit] = res.json()
    assert set(hit) == KEYS
    assert hit["conversationId"] == created["id"]
    assert hit["id"] == created["messages"][1]["id"]
    assert hit["messageIndex"] == 2
    assert hit["title"] == "Designing the pgvector schema"
    assert "HNSW" in hit["snippet"]
    assert hit["score"] == 1.0


def test_search_ranks_by_matched_terms_one_hit_per_conversation(client):
    make_conversation(client, title="Weak", messages=[{"role": "user", "content": "only pgvector here"}])
    make_conversation(
        client, title="Strong",
        messages=[{"role": "user", "content": "pgvector"}, {"role": "assistant", "content": "pgvector with an hnsw index"}],
    )
    hits = client.get("/search", params={"q": "pgvector hnsw"}).json()
    assert [h["title"] for h in hits] == ["Strong", "Weak"]
    assert hits[0]["score"] == 1.0 and hits[1]["score"] == 0.5


def test_search_no_match_and_wildcards_are_literal(client):
    make_conversation(client)
    assert client.get("/search", params={"q": "kubernetes"}).json() == []
    assert client.get("/search", params={"q": "100%"}).json() == []
