"""Key sets copied from frontend/src/types.ts. If the frontend types change, update these on purpose."""
from tests.conftest import make_conversation

FRONTEND_CONVERSATION = {"id", "title", "source", "createdAt", "messageCount", "summary", "tags", "messages"}
FRONTEND_OVERVIEW = {"stats", "recent", "distribution", "activity"}
FRONTEND_STATS = {"conversations", "messages", "sourcesConnected", "sourcesTotal", "memories"}


def test_frontend_contract_keys(client):
    make_conversation(client, source="gemini")
    client.get("/search", params={"q": "hnsw"})
    overview = client.get("/overview").json()
    assert set(overview) == FRONTEND_OVERVIEW
    assert set(overview["stats"]) == FRONTEND_STATS
    assert set(overview["recent"][0]) == FRONTEND_CONVERSATION
    assert set(client.get("/conversations").json()[0]) == FRONTEND_CONVERSATION
    assert set(overview["distribution"][0]) == {"source", "count"}
    assert set(overview["activity"][0]) == {"id", "kind", "text", "at"}
