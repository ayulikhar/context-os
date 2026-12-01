"""Integration checks for create_app(): route table, settings, per-app database wiring."""
import pytest
from fastapi import APIRouter
from fastapi.testclient import TestClient

from app import config
from app import factory
from app.api.route_guard import iter_http_routes, normalize_path
from app.api.router import ROUTERS
from app.config import Settings
from app.db import models  # noqa: F401  (registers tables)
from app.db.base import Base
from app.db.session import get_db
from app.factory import assert_unique_routes, create_app

EXPECTED_ROUTES = {
    ("GET", "/"),
    ("GET", "/health"),
    ("GET", "/overview"),
    ("GET", "/conversations"),
    ("POST", "/conversations"),
    ("GET", "/conversations/{}"),
    ("GET", "/sources"),
    ("GET", "/search"),
    ("POST", "/import/{}"),
    ("GET", "/me"),
    ("GET", "/tokens"),
    ("POST", "/tokens"),
    ("DELETE", "/tokens/{}"),
}


def _settings(tmp_path, name="app.db", **kw):
    return Settings(_env_file=None, database_url=f"sqlite:///{(tmp_path / name).as_posix()}", **kw)


HTTP_METHODS = {"get", "post", "put", "delete", "patch", "head", "options"}


def _served(app):
    """(method, normalised path) for every route in the OpenAPI schema. This is public API and, unlike
    `app.routes`, sees routes added through include_router on every FastAPI version."""
    return [(m.upper(), normalize_path(p)) for p, ops in app.openapi()["paths"].items() for m in ops if m in HTTP_METHODS]


def _body(title="Persist me"):
    return {"title": title, "source": "claude", "messages": [{"role": "user", "content": "hello persistence"}]}


def test_served_routes_are_exactly_the_expected_table_with_no_duplicates(tmp_path):
    served = _served(create_app(_settings(tmp_path)))
    assert len(served) == len(set(served)), "duplicate (method, path) served"
    assert set(served) == EXPECTED_ROUTES


def test_served_routes_are_exactly_those_of_the_registered_routers(tmp_path):
    registered = [(m, normalize_path(p)) for m, p, _ in iter_http_routes(*ROUTERS)]
    assert registered, "route inspection found nothing in the routers"
    assert sorted(registered) == sorted(_served(create_app(_settings(tmp_path)))), "something else is being served"


def test_every_registered_handler_lives_in_the_new_api_package():
    handlers = list(iter_http_routes(*ROUTERS))
    assert handlers
    for method, path, endpoint in handlers:
        assert endpoint.__module__.startswith("app.api."), f"{method} {path} handled by {endpoint.__module__}"


def _router_pair():
    a, b = APIRouter(prefix="/conversations"), APIRouter()

    @a.get("/{id}")
    def legacy(id: str):  # pragma: no cover
        return {}

    @b.get("/conversations/{conversation_id}")
    def new(conversation_id: str):  # pragma: no cover
        return {}

    return a, b, legacy, new


def test_duplicate_route_guard_raises():
    a, b, legacy, new = _router_pair()
    seen = [e for _, _, e in iter_http_routes(a, b)]
    assert seen == [legacy, new], "the guard must actually see both routes"
    with pytest.raises(RuntimeError, match="Duplicate routes"):
        assert_unique_routes(a, b)


def test_create_app_refuses_to_start_with_a_duplicate_route(tmp_path, monkeypatch):
    a, b, *_ = _router_pair()
    monkeypatch.setattr(factory, "ROUTERS", (*ROUTERS, a, b))
    with pytest.raises(RuntimeError, match="Duplicate routes"):
        create_app(_settings(tmp_path))


def test_root_welcome(tmp_path):
    with TestClient(create_app(_settings(tmp_path))) as c:
        res = c.get("/")
    assert res.status_code == 200
    assert res.json()["name"] == "ContextOS API" and res.json()["health"] == "/health"


def test_app_state_carries_the_settings_and_the_engine_built_from_them(tmp_path):
    settings = _settings(tmp_path)
    app = create_app(settings)
    assert app.state.settings is settings
    assert app.state.engine.url.database == (tmp_path / "app.db").as_posix()
    assert get_db not in app.dependency_overrides  # real wiring, nothing overridden


def test_data_survives_an_app_restart_using_only_factory_wiring(tmp_path):
    settings = _settings(tmp_path)
    first = create_app(settings)
    Base.metadata.create_all(first.state.engine)  # what `alembic upgrade head` does on PostgreSQL
    with TestClient(first) as c:
        assert c.post("/conversations", json=_body()).status_code == 201

    second = create_app(settings)  # simulates restarting the server
    with TestClient(second) as c:
        assert [x["title"] for x in c.get("/conversations").json()] == ["Persist me"]
        assert len(c.get("/search", params={"q": "persistence"}).json()) == 1


def test_each_app_uses_its_own_database(tmp_path):
    a, b = create_app(_settings(tmp_path, "a.db")), create_app(_settings(tmp_path, "b.db"))
    for app in (a, b):
        Base.metadata.create_all(app.state.engine)
    with TestClient(a) as ca, TestClient(b) as cb:
        ca.post("/conversations", json=_body("Only in A"))
        assert len(ca.get("/conversations").json()) == 1
        assert cb.get("/conversations").json() == []


def test_missing_database_url_gives_a_clear_error(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setitem(Settings.model_config, "env_file", None)  # ignore a developer's real .env
    config.get_settings.cache_clear()
    try:
        with pytest.raises(RuntimeError, match="DATABASE_URL"):
            config.get_settings()
    finally:
        config.get_settings.cache_clear()
