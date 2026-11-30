# ContextOS

A personal AI memory layer. Import your conversations from ChatGPT, Claude and Gemini, search them, and (as the project grows) chat with different models using that memory and expose it to other AI apps over MCP.

**Core idea: memory belongs to the user, not to the AI model.**

## Status

| Milestone | State |
|---|---|
| Phase 1 backend (FastAPI, PostgreSQL, Alembic, tests) | Done |
| Frontend v2 (Home, Library, reader, Settings, import wizard) | Built |
| 0. Close-out (CI, Docker database, pinned Python) | In progress |
| 1. Identity and scoping | Next |
| 2. Importers, 3. Retrieval and embeddings, 4. AI workspace, 5. Arena, 6. Knowledge layer, 7. MCP, 8. Managed AI | Planned |

Decisions are recorded in `docs/adr/`.

## Prerequisites

- Python 3.12 (3.13 works). Check with `py -0p`.
- Node.js 22.
- Docker Desktop, for PostgreSQL with pgvector.

## Quick start (Windows PowerShell)

```powershell
# 1. Python environment
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt

# 2. Configuration (edit .env and replace every CHANGE_ME; keep the two passwords identical)
Copy-Item .env.example .env

# 3. Database (PostgreSQL 16 + pgvector on port 5433)
docker compose up -d db
python -m alembic upgrade head

# 4. Check everything
.\scripts\doctor.ps1

# 5. Run the API (http://127.0.0.1:8000/docs)
uvicorn app.main:app --reload --port 8000
```

Frontend, in a second window:

```powershell
cd frontend
npm install
npm run dev        # http://localhost:5173
```

Create `frontend\.env.local` with `VITE_USE_MOCK=false` and `VITE_API_URL=/api` to use the real backend. With `VITE_USE_MOCK=true` the UI runs on sample data.

## Tests

```powershell
python -m pytest -q          # backend; uses an isolated in-memory SQLite database
cd frontend; npm run build   # type-checks and builds the frontend
```

CI (`.github/workflows/ci.yml`) runs the backend tests, applies the migrations to a real PostgreSQL with pgvector, checks that the models match the schema, and builds the frontend.

## Layout

```
app/            FastAPI backend (api, services, db, config)
alembic/        database migrations
tests/          backend tests
frontend/       React + TypeScript + Vite
scripts/        doctor.ps1 (environment check), check_pgvector.py
docs/adr/       architecture decision records
```

## Security notes

- Never commit `.env`. `scripts/doctor.ps1` verifies it is git-ignored.
- There is no authentication yet. Do not expose the API beyond localhost until Milestone 1 and the session work are complete.
