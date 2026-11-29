"""Route-table inspection that does not depend on FastAPI's route classes.

Routes are read by duck typing (`path`, `methods`, `endpoint`) because `isinstance(route, APIRoute)` proved
unreliable across FastAPI/Starlette versions: a guard built on it silently saw an empty table. This module
imports no framework code, so it is unit-tested with plain stand-in objects.
"""
import re
from collections.abc import Iterator
from typing import Any

_PATH_PARAM = re.compile(r"\{[^}]+\}")


def normalize_path(path: str) -> str:
    """`/x/{id}` and `/x/{conversation_id}` are the same route as far as matching is concerned."""
    return _PATH_PARAM.sub("{}", path)


def endpoint_name(endpoint: Any) -> str:
    return f"{getattr(endpoint, '__module__', '?')}.{getattr(endpoint, '__name__', repr(endpoint))}"


def iter_http_routes(*containers: Any) -> Iterator[tuple[str, str, Any]]:
    """Yield (method, path, endpoint) for every HTTP route directly registered on each container (an
    `APIRouter`, or anything with a `.routes` list). Mounts and websockets are skipped; the implicit HEAD
    that Starlette adds next to GET is ignored.

    Pass the *leaf routers* you define, not the application: in recent FastAPI versions `app.routes` does not
    expose routes that came in through `include_router` as plain route objects, but a router's own decorated
    routes always carry their full path (prefix included)."""
    for container in containers:
        for route in getattr(container, "routes", []):
            path = getattr(route, "path", None)
            methods = getattr(route, "methods", None)
            endpoint = getattr(route, "endpoint", None)
            if not isinstance(path, str) or not methods or endpoint is None:
                continue
            for method in sorted(set(methods) - {"HEAD"}):
                yield method, path, endpoint


def find_duplicates(*containers: Any) -> list[str]:
    seen: dict[tuple[str, str], str] = {}
    duplicates: list[str] = []
    for method, path, endpoint in iter_http_routes(*containers):
        key = (method, normalize_path(path))
        owner = endpoint_name(endpoint)
        if key in seen:
            duplicates.append(f"{method} {path} ({seen[key]} and {owner})")
        else:
            seen[key] = owner
    return duplicates


def assert_unique_routes(*containers: Any) -> None:
    """Raise at startup if two handlers claim the same method and path (FastAPI would silently let the
    first registration win, so a leftover legacy route could shadow a database-backed one)."""
    duplicates = find_duplicates(*containers)
    if duplicates:
        raise RuntimeError("Duplicate routes registered: " + "; ".join(duplicates))
