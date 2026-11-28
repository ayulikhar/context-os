# ContextOS frontend

React + TypeScript + Vite. Runs on mock data by default.

## Run (PowerShell, from the project root)

    cd frontend
    npm install
    npm run dev

Open http://localhost:5173. Run `npm run build` to type-check and produce a production build.

## Connecting to FastAPI

1. Start the backend: `uvicorn app.main:app --reload --port 8000` (adjust the module path).
2. Copy `.env.example` to `.env.local` and set `VITE_USE_MOCK=false`.
3. Vite proxies `/api/*` to `http://127.0.0.1:8000/*` (see `vite.config.ts`). Add CORS or change the proxy target if needed.

All backend calls live in `src/services/api.ts`. The endpoint paths there are proposals:
GET /overview, /conversations, /conversations/{id}, /search?q=, /sources, /health and POST /import/{source}.

## Layout

    src/
      data/mock.ts          mock data (only used through services/api.ts)
      services/api.ts       API layer: mock or fetch
      hooks/useAsync.ts     loading/error/data hook
      context/              import dialog state
      components/layout/    AppShell, Sidebar, Header
      components/ui/        Icon, Panel, StatCard, SourceBadge, States
      components/           SearchBox, ImportDialog
      pages/                Overview, MemorySearch, Conversations, Sources, Settings
      styles/global.css     design tokens (CSS variables) and styles
