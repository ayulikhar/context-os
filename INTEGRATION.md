# Integrating the Phase 1 backend with the existing `app/main.py`

Goal: `app/main.py` becomes a two-line entry point. `create_app()` in `app/factory.py` is the only place that
builds the application, so there is exactly one set of routes and they are all database-backed.

## What changes in the project

| File | Status | Why |
|---|---|---|
| `app/main.py` | **replaces your file** | Only `app = create_app()`. The old routes and in-memory storage go away. |
| `app/factory.py` | replaces Phase 1 version | Builds the engine per app, stores `settings`/`engine`/`session_factory` on `app.state`, refuses to start on duplicate routes. |
| `app/db/session.py` | replaces Phase 1 version | `get_db` reads the session factory from `request.app.state`, so it follows the app's settings. No module globals. |
| `app/config.py` | replaces Phase 1 version | Missing `DATABASE_URL` now fails with a message that says what to do. |
| `app/api/routers/root.py`, `app/api/router.py` | new / replaces | Keeps a `GET /` welcome endpoint. |
| `app/services/uploads.py` | replaces Phase 1 version | Real JSON and ZIP validation. |
| `alembic/env.py` | replaces Phase 1 version | Accepts an explicit `sqlalchemy.url` (used by the migration test); logging no longer disables other loggers. |
| `tests/test_*.py` (4 files) | new | See "Verify". |

Delete `app/main.py.example` from the earlier zip; it is obsolete.

## Steps (PowerShell, from D:\ContextOS)

    # 0. Safety net
    git status                                   # should be clean
    git switch -c phase1-backend

    # 1. Read the old main.py and note anything beyond health/conversations/sources/root
    Get-Content app\main.py
    Select-String -Path app\*.py,tests\*.py -Pattern "app\.main|from app import|schemas"

    # 2. Back up, then extract the new files to a temp folder
    Copy-Item app\main.py app\main.py.bak        # untracked backup; git history also has it
    Expand-Archive "$HOME\Downloads\contextos-backend-integration.zip" -DestinationPath "$env:TEMP\ctxos-int" -Force

    # 3. Copy over (this replaces app\main.py and the five other changed files listed above)
    Copy-Item "$env:TEMP\ctxos-int\*" D:\ContextOS -Recurse -Force
    Remove-Item app\main.py.example -ErrorAction SilentlyContinue

    # 4. Configuration: .env in the project root (never committed)
    if (-not (Test-Path .env)) { Copy-Item .env.example .env }   # then edit DATABASE_URL

    # 5. Database
    .\.venv\Scripts\Activate.ps1
    alembic upgrade head

    # 6. Confirm the route table: each (method, path) once, none from legacy code
    python -c "from app.main import app; from fastapi.routing import APIRoute; [print(sorted(r.methods), r.path, r.endpoint.__module__) for r in app.routes if isinstance(r, APIRoute)]"

    # 7. Run
    uvicorn app.main:app --reload --port 8000

    # 8. Smoke test persistence
    $body = '{"title":"Smoke test","source":"claude","messages":[{"role":"user","content":"hello persistence"}]}'
    Invoke-RestMethod http://127.0.0.1:8000/ 
    Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/conversations -ContentType "application/json" -Body $body
    # stop uvicorn (Ctrl+C), start it again, then:
    Invoke-RestMethod http://127.0.0.1:8000/conversations     # "Smoke test" is still there

    # 9. Clean up once happy
    Remove-Item app\main.py.bak
    Remove-Item "$env:TEMP\ctxos-int" -Recurse

Rollback: `Copy-Item app\main.py.bak app\main.py -Force` (or `git restore app/main.py`).

## Things to check in step 1

- **Old root message.** If the old `/` returned something other than `"Welcome to ContextOS"`, edit `app/api/routers/root.py`.
- **Old tests.** Any test that does `from app.main import app` now builds the real app and needs `DATABASE_URL`, and it
  will hit PostgreSQL. Move such tests to the `client` fixture in `tests/conftest.py` (SQLite, isolated). Tests that
  asserted the old in-memory behaviour should be deleted or rewritten; the data now lives in the database.
- **Old storage module / `app/schemas.py`.** If nothing imports them after this change (check the `Select-String` output),
  remove the in-memory storage module. `app/schemas.py` can stay until you decide to delete it; the new code does not use it.
- **Non-overlapping old routes.** If the old file had any other route you still want, add it as a router under
  `app/api/routers/` and list it in `app/api/router.py`. Do not register routes on `app` in `main.py`.

## How the wiring works

1. `app.main` imports and calls `create_app()` once.
2. `create_app()` takes `Settings` (default: `get_settings()`, read from environment variables, then `D:\ContextOS\.env`
   regardless of the current directory) and stores it as `app.state.settings`.
3. It builds the SQLAlchemy engine from `settings.database_url` (psycopg 3 for PostgreSQL) and a session factory, both on `app.state`.
4. Every handler gets its session from `get_db`, which opens one from `request.app.state.session_factory`.
5. `assert_unique_routes(app)` runs before the app is returned: a duplicate method+path stops startup with an error that names both handlers.
6. The engine is disposed at shutdown.

Alembic uses the same `DATABASE_URL` through `get_settings()`.

## Upload validation (POST /import/{source})

Order of checks: extension (415), empty (400), size (413, checked from the file size before any parsing), then content.

- **JSON:** streamed and parsed one top-level element at a time (about one chunk plus the largest element in memory,
  not the whole file). Must be UTF-8 (a BOM is accepted) and a single array or object; trailing commas, single quotes, NaN/Infinity,
  trailing data, truncation and over-deep nesting give 400 with the character position. Runs in a worker thread.
- **ZIP:** the central directory is parsed, then every entry is streamed through `zipfile.testzip()` to verify local
  headers and CRC-32. Rejected with 400: corrupt or truncated archives, empty archives, password-protected archives, more than 10,000 entries,
  or more than 2 GiB declared uncompressed size (limits at the top of `uploads.py`).
- A valid file still gets the explicit 501 "not implemented" response; nothing is stored.
- Known cost: a large, valid zip is fully decompressed once for the CRC check (CPU, not memory).

## Verify

    pip install -r requirements-dev.txt
    pytest -q                                   # everything, including the existing tests
    pytest tests/test_upload_validation_unit.py -q   # needs no database or FastAPI
    pytest tests/test_app_factory.py tests/test_migrations.py -q

`test_migrations.py` runs `alembic upgrade head`, compares the result with the models, checks a CHECK constraint is
enforced, then downgrades, all on a throwaway SQLite file. To run the same migration by hand:

    $env:DATABASE_URL = "sqlite:///./migration_check.db"
    alembic upgrade head; alembic check; alembic downgrade base
    Remove-Item .\migration_check.db; Remove-Item Env:DATABASE_URL
