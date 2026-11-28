"""Tests run against an isolated in-memory SQLite database; PostgreSQL is never touched."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import Settings
from app.db import models  # noqa: F401  (registers tables)
from app.db.base import Base
from app.db.session import get_db
from app.factory import create_app


@pytest.fixture()
def engine():
    eng = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(eng)
    yield eng
    eng.dispose()


@pytest.fixture()
def client(engine):
    factory = sessionmaker(bind=engine, expire_on_commit=False)

    def override_get_db():
        with factory() as session:
            yield session

    settings = Settings(_env_file=None, database_url="sqlite://", max_upload_mb=1)
    app = create_app(settings)
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c


def make_conversation(client, **overrides):
    payload = {
        "title": "Designing the pgvector schema",
        "source": "chatgpt",
        "summary": "Index trade-offs",
        "tags": ["postgres"],
        "messages": [
            {"role": "user", "content": "Which pgvector index should I use?"},
            {"role": "assistant", "content": "HNSW gives better recall than IVFFlat for small corpora."},
        ],
        **overrides,
    }
    res = client.post("/conversations", json=payload)
    assert res.status_code == 201, res.text
    return res.json()
