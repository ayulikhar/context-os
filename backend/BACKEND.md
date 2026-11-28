# ContextOS backend, Phase 1

Everything here is additive. Existing `app/main.py`, `app/schemas.py`, `app/__init__.py`, `.gitignore` and `frontend/` are not touched.

## Install (PowerShell, from D:\ContextOS)

    # 1. Extract to a temp folder and check for name clashes BEFORE copying
    Expand-Archive "$HOME\Downloads\contextos-backend-phase1.zip" -DestinationPath "$env:TEMP\ctxos-p1" -Force
    $base = "$env:TEMP\ctxos-p1\"
    Get-ChildItem "$env:TEMP\ctxos-p1" -Recurse -File | ForEach-Object {
      $rel = $_.FullName.Substring($base.Length)
      if (Test-Path "D:\ContextOS\$rel") { "ALREADY EXISTS: $rel" }
    }
    # 2. If nothing printed (or you have resolved the clashes), copy in:
    Copy-Item "$env:TEMP\ctxos-p1\*" "D:\ContextOS" -Recurse

    cd D:\ContextOS
    .\.venv\Scripts\Activate.ps1
    pip install -r requirements-dev.txt

Then wire the new routes into your app: see `app/main.py.example`, and append `gitignore.additions.txt` to `.gitignore`.

## PostgreSQL on Windows

    winget install PostgreSQL.PostgreSQL.16          # or use the EDB installer; remember the postgres password
    $psql = "C:\Program Files\PostgreSQL\16\bin\psql.exe"   # adjust to your version
    $env:PGPASSWORD = "<your postgres superuser password>"
    & $psql -U postgres -c "CREATE ROLE contextos WITH LOGIN PASSWORD 'choose-a-password';"
    & $psql -U postgres -c "CREATE DATABASE contextos OWNER contextos;"
    Remove-Item Env:PGPASSWORD

    Copy-Item .env.example .env
    # edit .env and set DATABASE_URL=postgresql+psycopg://contextos:choose-a-password@localhost:5432/contextos

If the password has special characters (`@ : / %`), URL-encode them in `DATABASE_URL`.

## Migrate, run, test

    alembic upgrade head
    uvicorn app.main:app --reload --port 8000
    pytest -q                      # SQLite in memory; never touches PostgreSQL

Interactive docs: http://127.0.0.1:8000/docs. The frontend: set `VITE_USE_MOCK=false` in `frontend/.env.local`.

## Database architecture

- `conversations`: UUID pk, `title`, `source` (CHECK in chatgpt/claude/gemini/manual), `created_at` (when it happened), `imported_at` (when stored here; drives "last import"), `summary` (nullable), `tags` (JSONB on PostgreSQL). Indexes on `created_at` and `(source, created_at)`.
- `messages`: UUID pk, `conversation_id` FK (ON DELETE CASCADE), `role` (CHECK user/assistant/system), `content` (Text), `timestamp`, `position` (0-based order). `UNIQUE (conversation_id, position)` guarantees order and serves as the lookup index.
- `activity_events`: real events only (a search ran; a conversation was stored from a platform source). Feeds the dashboard's activity list.
- All timestamps are timezone-aware (`timestamptz`; a `UTCDateTime` type enforces the same on SQLite). Naive datetimes in requests are rejected.
- Message counts are computed with a correlated subquery, so list endpoints never load messages.
- Future vectors: a separate `message_chunks` table with a pgvector column, so re-chunking never touches raw messages (noted in `app/db/models.py`).

## Layout

    app/
      config.py            settings from env / .env (DATABASE_URL required; no fallback DB)
      domain.py            Literals shared by models and schemas
      factory.py           create_app(): CORS, error handler, routers
      main.py.example      two-line entry point (does not replace your main.py)
      db/                  base.py, types.py, models.py, session.py (get_db dependency)
      api/                 schemas.py (camelCase contract), mappers.py, deps.py, router.py, routers/*
      services/            conversations, overview, sources, search, text, activity, uploads
    alembic/               env.py, versions/0001_initial_schema.py
    tests/                 conftest.py + 7 test modules
    alembic.ini, requirements*.txt, .env.example, pytest.ini, gitignore.additions.txt

## Dependencies added

Runtime: fastapi, uvicorn[standard], pydantic>=2.7, pydantic-settings, sqlalchemy>=2.0.30, alembic, psycopg[binary]>=3.2, python-multipart.
Dev: pytest, httpx. (Check `pip list` first; some may already be in your venv.)

## Endpoints (examples are illustrative, written by hand from the response models)

GET /health

    200 {"status":"ok","database":"ok"}
    503 {"status":"degraded","database":"error"}

POST /conversations

    {"title":"Designing the pgvector schema","source":"chatgpt","createdAt":"2026-11-20T10:00:00Z",
     "summary":"Index trade-offs","tags":["postgres"],
     "messages":[{"role":"user","content":"Which index?"},{"role":"assistant","content":"HNSW."}]}
    201 {"id":"3f2c…","title":"Designing the pgvector schema","source":"chatgpt","createdAt":"2026-11-20T10:00:00Z",
         "messageCount":2,"summary":"Index trade-offs","tags":["postgres"],
         "messages":[{"id":"…","role":"user","content":"Which index?","timestamp":"2026-11-20T10:00:00Z"}, …]}
    422 on blank title, unknown source/role, naive datetime, unknown fields

GET /conversations?limit=50&offset=0&source=claude

    200 [ {…conversation with "messages": []…} ]      header: X-Total-Count: 123

GET /conversations/{id}?message_limit=500&message_offset=0

    200 conversation with ordered messages ("messageCount" is the full count)
    404 {"detail":"Conversation not found"}   (also for malformed ids)

GET /overview

    200 {"stats":{"conversations":3,"messages":6,"sourcesConnected":2,"sourcesTotal":3,"memories":0},
         "recent":[…up to 5 conversations, messages empty…],
         "distribution":[{"source":"chatgpt","count":2},{"source":"claude","count":1},{"source":"gemini","count":0}],
         "activity":[{"id":"…","kind":"search","text":"Searched “hnsw”","at":"2026-11-28T09:00:00Z"}]}

GET /sources

    200 [{"id":"chatgpt","status":"imported","conversations":2,"messages":4,"lastImport":"2026-11-28T09:00:00Z",
          "exportHint":"…","fileHint":"…"}, {"id":"claude","status":"not_connected","conversations":0,…,"lastImport":null}, …]

GET /search?q=hnsw&limit=20

    200 [{"id":"<message id>","conversationId":"…","source":"chatgpt","title":"…","snippet":"HNSW gives better recall…",
          "score":1.0,"date":"…","messageIndex":2}]        ([] when nothing matches or the database is empty)

POST /import/{source}   (multipart field `file`, .json or .zip)

    501 {"status":"not_implemented","message":"The chatgpt file was received and passed validation, but chatgpt import
          processing is not implemented yet. Nothing was imported or stored.","source":"chatgpt",
          "filename":"conversations.json","bytesReceived":10,"imported":0}
    400 empty / malformed file    413 over MAX_UPLOAD_MB    415 not .json/.zip    422 unknown source or missing file

## Frontend contract check

Done by reading `frontend/src/types.ts` and `frontend/src/services/api.ts`; `tests/test_contract.py` pins the key sets. Paths, methods, camelCase keys, array vs object shapes, ISO datetimes and the multipart field `file` all match.

Two places where the frontend needs a small change (the task said not to touch it, so these are reported, not fixed):

1. **`manual` source.** `SourceId` in `frontend/src/types.ts` has no `manual`, and `SOURCE_META[source]` in `src/lib/sources.ts` would be `undefined`, so `SourceBadge` throws for any manual conversation. Fix: add `'manual'` to `SourceId` and `manual: { name: 'Manual', color: 'var(--faint)' }` to `SOURCE_META` (keep `SOURCE_IDS` as is). Until then, avoid creating `manual` conversations that the UI will render.
2. **Import errors.** The 501 body is explicit, but `api.ts` throws a generic `Request failed: 501 Not Implemented` and the dialog shows only that. Reading the JSON `message` in `http()` would surface the explanation.

## Known limitations

- **Not executed here.** The authoring sandbox had no PostgreSQL and no network, so the test suite, the migration and the endpoints were not run; only byte-compilation and the pure text helpers were. Run `pytest -q` and `alembic upgrade head` first and expect to fix small issues.
- **I did not see your existing `app/main.py` or `app/schemas.py`.** Integrate via `main.py.example`; `app/schemas.py` is untouched and unused by the new code (new contract models live in `app/api/schemas.py`).
- Search is plain keyword matching (`lower(content) LIKE`), one best message per conversation; `score` is the fraction of query terms found, not a semantic similarity. It scans the table; move to full-text search or pg_trgm if it gets slow.
- `memories` is always 0. `/sources` never reports `importing` or `error` (no import jobs exist yet).
- Search queries are stored in `activity_events` (visible on the dashboard). Remove `activity.record` in `routers/search.py` if you don't want that.
- Uploads are validated by extension, signature and size, but Starlette still spools the whole upload to a temp file before the handler runs, so the size limit stops reading rather than preventing the transfer.
- The list endpoint returns a plain array (frontend contract) with the total in `X-Total-Count`; the frontend does not paginate yet, so it shows the first 50.
- No update/delete endpoints and no dedupe key (e.g. an `external_id` per source); both belong with the Phase 2 importers.
- No authentication; CORS is limited to the configured local frontend origins.
