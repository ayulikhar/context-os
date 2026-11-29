"""Unit tests for app.api.route_guard using stand-in route objects (no FastAPI needed)."""
from types import SimpleNamespace

from app.api.route_guard import assert_unique_routes, find_duplicates, iter_http_routes, normalize_path


def handler_a(): ...
def handler_b(): ...


def route(path, methods, endpoint=handler_a):
    return SimpleNamespace(path=path, methods=set(methods), endpoint=endpoint)  # deliberately NOT an APIRoute


def app_with(*routes):
    return SimpleNamespace(routes=list(routes))


def test_routes_are_recognised_without_isinstance_checks():
    app = app_with(route("/a", {"GET"}), route("/b", {"GET", "POST"}))
    assert list(iter_http_routes(app)) == [("GET", "/a", handler_a), ("GET", "/b", handler_a), ("POST", "/b", handler_a)]


def test_duplicate_with_different_param_names_is_detected():
    app = app_with(route("/conversations/{id}", {"GET"}, handler_a), route("/conversations/{conversation_id}", {"GET"}, handler_b))
    [msg] = find_duplicates(app)
    assert "handler_a" in msg and "handler_b" in msg
    try:
        assert_unique_routes(app)
    except RuntimeError as e:
        assert "Duplicate routes" in str(e)
    else:
        raise AssertionError("expected RuntimeError")


def test_same_path_with_different_methods_is_fine():
    assert_unique_routes(app_with(route("/conversations", {"GET"}), route("/conversations", {"POST"}, handler_b)))


def test_implicit_head_is_ignored():
    app = app_with(route("/x", {"GET", "HEAD"}, handler_a), route("/y", {"GET", "HEAD"}, handler_b))
    assert [m for m, _, _ in iter_http_routes(app)] == ["GET", "GET"]
    assert find_duplicates(app) == []


def test_mounts_and_websockets_are_skipped():
    mount = SimpleNamespace(path="/static", routes=[])
    websocket = SimpleNamespace(path="/ws", endpoint=handler_a)  # no methods
    assert list(iter_http_routes(app_with(mount, websocket))) == []


def test_normalize_path():
    assert normalize_path("/import/{source}") == "/import/{}"
    assert normalize_path("/a/{x}/b/{y}") == "/a/{}/b/{}"


def test_duplicates_are_found_across_containers():
    a = app_with(route("/conversations/{id}", {"GET"}, handler_a))
    b = app_with(route("/conversations/{other}", {"GET"}, handler_b))
    assert find_duplicates(a) == [] and find_duplicates(b) == []
    assert len(find_duplicates(a, b)) == 1
