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
from app.services import identity
from app.services import tokens as token_service


@pytest.fixture()
def engine():
    eng = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(eng)
    yield eng
    eng.dispose()


@pytest.fixture()
def session_factory(engine):
    return sessionmaker(bind=engine, expire_on_commit=False)


def _client_for(session_factory, **settings_overrides):
    def override_get_db():
        with session_factory() as session:
            yield session

    settings = Settings(_env_file=None, database_url="sqlite://", max_upload_mb=1, **settings_overrides)
    app = create_app(settings)
    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


@pytest.fixture()
def client(session_factory):
    """Default 'local' mode: requests without credentials run as the built-in local user."""
    with _client_for(session_factory) as c:
        yield c


@pytest.fixture()
def token_mode_client(session_factory):
    """'token' mode: every request needs a bearer token."""
    with _client_for(session_factory, auth_mode="token") as c:
        yield c


@pytest.fixture()
def make_user(session_factory):
    """Create a user with their own workspace and an API token. Returns (principal, plaintext_token)."""

    def _make(email: str, scopes=("memory:read", "memory:write")):
        with session_factory() as s:
            principal = identity.create_user_with_workspace(s, email, email.split("@")[0])
            s.commit()
            created = token_service.create_token(s, principal, name="test", scopes=list(scopes))
            s.commit()
        return principal, created.plaintext

    return _make


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def make_conversation(client, headers=None, **overrides):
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
    res = client.post("/conversations", json=payload, headers=headers)
    assert res.status_code == 201, res.text
    return res.json()
