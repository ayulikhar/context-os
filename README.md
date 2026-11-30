<div align="center">

# ContextOS

### Your AI memory, under your control.

A personal memory layer for AI conversations. Import your ChatGPT, Claude and Gemini history, search all of it in one place, and (coming next) chat with any model using your own context or plug your memory into Claude Desktop over MCP.

[![CI](https://github.com/OWNER/REPO/actions/workflows/ci.yml/badge.svg)](https://github.com/OWNER/REPO/actions/workflows/ci.yml)
![Status](https://img.shields.io/badge/status-in%20development-orange)
![License](https://img.shields.io/badge/license-MIT-green)

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Pydantic](https://img.shields.io/badge/Pydantic-v2-E92063?logo=pydantic&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-D71F00?logo=sqlalchemy&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?logo=typescript&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-5-646CFF?logo=vite&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-pgvector-2496ED?logo=docker&logoColor=white)
![MCP](https://img.shields.io/badge/MCP-planned-8A2BE2)

<!-- Replace with a 10 to 20 second screen recording of: search, then click a result, then the highlighted message -->
<img src="docs/images/demo.gif" alt="ContextOS demo: search across conversations and jump to the exact message" width="820">

</div>

---

## Why this exists

Every AI assistant keeps its own silo. Months of decisions, code reviews and research live in ChatGPT, Claude and Gemini, and switching between them means starting from zero.

**Core idea: memory belongs to the user, not to the model.**

ContextOS pulls that history into one database you own, makes it searchable with citations back to the original message, and is designed so any model, or any MCP-compatible app, can use it as context.

## What works today

| | |
|---|---|
| **Search** | Keyword search over every stored message, ranked, with highlighted snippets. Results link straight to the matching message in the reader. |
| **Library** | Conversations grouped by month, filtered by source, paged from the API. A reading view highlights your query and scrolls to the hit. |
| **Dashboard** | A time-of-day greeting, animated totals, a conversations-per-month chart, a source ring chart and a "From your archive" card that resurfaces older conversations. |
| **Guided first run** | A welcome flow for an empty library, a progress checklist, and a three-step import wizard. |
| **Safe uploads** | Export files are validated before anything is stored: JSON is stream-parsed with bounded memory, and ZIP archives are structurally and CRC checked. |
| **Solid data layer** | PostgreSQL with Alembic migrations, UUID keys, timezone-aware timestamps and database-level constraints. |

> **Honest status:** the platform importers, semantic search, multi-model chat, Model Arena, knowledge layer and MCP server are designed and scheduled (see the [roadmap](#roadmap)) but **not built yet**. The import endpoint validates files and then returns an explicit `501 Not Implemented`; it never pretends to import.

## Where it is going

```mermaid
flowchart LR
    subgraph Sources
      A[ChatGPT export]
      B[Claude export]
      C[Gemini export]
    end
    A & B & C --> I[Importers<br/>dedupe + provenance]
    I --> M[(PostgreSQL<br/>+ pgvector)]
    M --> R[Hybrid retrieval<br/>keyword + semantic + citations]
    R --> W[Multi-model workspace<br/>BYOK: OpenAI, Anthropic, Gemini]
    R --> X[Model Arena<br/>same context, side by side]
    R --> P[MCP server]
    P --> D[Claude Desktop and other MCP clients]
    W --> U[React UI]
    X --> U
```

One memory core, two doors: the in-app workspace and the MCP server call the same retrieval services. There is no second copy of the data.

## Engineering highlights

- **Application factory with per-app wiring.** Settings, the SQLAlchemy engine and the session factory live on `app.state`, so two app instances never share a database by accident.
- **Startup guard against duplicate routes.** FastAPI silently lets the first of two identical routes win. ContextOS refuses to start instead, and the guard is unit-tested against stand-in route objects.
- **Streaming JSON validator.** Validates exports one element at a time with memory proportional to the largest element, not the file. Tested with chunk sizes down to one byte so numbers, strings and multibyte characters are split across every boundary.
- **Contract tests pin the API to the UI.** Backend response keys are asserted against the frontend's TypeScript types, so the two cannot drift silently.
- **One timestamp type for two databases.** A custom `UTCDateTime` keeps timestamps timezone-aware on PostgreSQL and SQLite, so fast in-memory tests behave like production.
- **Migrations verified against real PostgreSQL.** CI applies them, runs `alembic check` for drift and confirms pgvector works.
- **Decisions are written down.** Architecture choices and their trade-offs live in [`docs/adr/`](docs/adr/).
- **Accessible, restrained UI.** Warm dark theme, keyboard shortcut (`Ctrl+K`), focus states, and every animation switches off under `prefers-reduced-motion`.

## Tech stack

| Layer | Choices |
|---|---|
| Backend | Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic, psycopg 3 |
| Database | PostgreSQL 16 with pgvector (Docker), SQLite for isolated tests |
| Frontend | React 18, TypeScript, Vite, React Router. No state library, no UI kit |
| Quality | pytest, GitHub Actions, type-checked build, contract and migration tests |
| Planned | Embeddings and hybrid retrieval, official OpenAI / Anthropic / Google SDKs behind one provider interface, MCP Python SDK |

## Quick start

**Prerequisites:** Python 3.12, Node.js 22, Docker Desktop.

```powershell
# 1. Python environment
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt

# 2. Configuration: edit .env, replace every CHANGE_ME, keep the two passwords identical
Copy-Item .env.example .env

# 3. Database: PostgreSQL 16 + pgvector on port 5433
docker compose up -d db
python -m alembic upgrade head

# 4. Check the environment
.\scripts\doctor.ps1

# 5. Run the API at http://127.0.0.1:8000/docs
uvicorn app.main:app --reload --port 8000
```

Frontend, in a second terminal:

```powershell
cd frontend
npm install
npm run dev          # http://localhost:5173
```

Create `frontend/.env.local` with `VITE_USE_MOCK=false` and `VITE_API_URL=/api` to use the real backend. With `VITE_USE_MOCK=true` the UI runs on built-in sample data, which is handy for a quick look.

<details>
<summary>macOS / Linux</summary>

```bash
python3.12 -m venv .venv && source .venv/bin/activate
python -m pip install -r requirements-dev.txt
cp .env.example .env            # then edit it
docker compose up -d db
python -m alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

</details>

## API at a glance

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Liveness plus a database round trip |
| GET | `/overview` | Dashboard statistics, recent conversations, source distribution |
| GET | `/conversations` | Paged list, newest first (`limit`, `offset`, `source`); total in `X-Total-Count` |
| GET | `/conversations/{id}` | One conversation with ordered messages |
| POST | `/conversations` | Create a conversation with messages |
| GET | `/sources` | Per-platform statistics |
| GET | `/search?q=` | Keyword search with snippets and scores |
| POST | `/import/{source}` | Validates an export file; returns `501` until importers land |

Interactive docs are served at `/docs`. Response shapes are camelCase and match `frontend/src/types.ts`.

## Testing

```powershell
python -m pytest -q          # backend; isolated in-memory SQLite database
cd frontend; npm run build   # type-checks and builds the frontend
```

GitHub Actions runs the backend tests, applies the migrations to PostgreSQL with pgvector, checks that the models match the schema, and builds the frontend on every push and pull request.

## Project layout

```
app/            FastAPI backend: api (routers, schemas), services, db, config, factory
alembic/        Database migrations
tests/          Backend tests (API, contracts, uploads, migrations, factory)
frontend/       React + TypeScript + Vite
scripts/        doctor.ps1 environment check, pgvector check
docs/adr/       Architecture decision records
```

## Roadmap

- [x] **Phase 1:** FastAPI backend, PostgreSQL, Alembic, validated uploads, keyword search, tests
- [x] **Frontend v2:** search-first UI, library and reader, charts, guided import
- [ ] **0. Close-out:** CI, pinned Python, Docker pgvector database *(in progress)*
- [ ] **1. Identity and scoping:** users, workspaces, a principal on every service call
- [ ] **2. Importers:** ChatGPT, Claude and Gemini exports with dedupe and provenance
- [ ] **3. Memory intelligence:** chunking, embeddings, pgvector, hybrid retrieval, citations
- [ ] **3.5 MCP v0:** read-only stdio server for Claude Desktop
- [ ] **4. AI workspace:** bring-your-own-key chat with streaming and "memories used"
- [ ] **5. Model Arena:** same context, several models, side-by-side comparison
- [ ] **6. Knowledge layer:** evidence-backed facts, projects and temporal updates
- [ ] **7. Remote MCP and 8. Managed AI**

The full design, including the database schema and MCP architecture, is in the architecture document (`docs/architecture.md`).

## Security and privacy

- Secrets live in `.env`, which is git-ignored; `scripts/doctor.ps1` verifies it.
- Uploads are size-limited and validated before use.
- There is **no authentication yet**. Run it on localhost only until the identity work lands.
- Design principle: nothing leaves your machine unless you choose a provider, and sending history to a model will always be an explicit, visible action.

## Contributing

Issues and ideas are welcome. Run `python -m pytest -q` and `npm run build` before opening a pull request.

## License

MIT. See [LICENSE](LICENSE).

---

<div align="center">

Built by **Ayush Likhar** · [LinkedIn](https://www.linkedin.com/in/ayush-likhar-2a067a273/) · [Portfolio](https://YOUR-SITE)

</div>