# Deployment

## Stage 1: public demo (GitHub Pages)

The frontend is built with `VITE_USE_MOCK=true` and published as a static site. There is no backend and no real data. Visitors
get the full interface on built-in sample data; imports run in the browser only and nothing is uploaded.

- Workflow: `.github/workflows/deploy-demo.yml` (runs on every push to `main` that touches `frontend/`)
- URL: `https://<user>.github.io/<repo>/`
- Setup: repository **Settings > Pages > Source: GitHub Actions**; the repository must be public

How it works: `VITE_BASE` sets Vite's base path, the router reads it as its `basename`, and `404.html` is a copy of
`index.html` so deep links survive a refresh.

## Before making the repository public

- No `.env` has ever been committed: `git log --all --oneline -- .env` prints nothing
- No real passwords in history (see the search command in the setup guide)
- `.env.example` contains only placeholders

## Stage 2 (planned): live API demo on free tiers

Verified against provider documentation in November 2026. Limits change, so re-check before relying on them.

| Piece | Choice | Notes |
|---|---|---|
| Database | Neon Free | No expiry, 1 GB, pgvector available, suspends after 5 idle minutes |
| API | Render free web service | No card needed. Sleeps after 15 idle minutes and takes about a minute to wake. Ephemeral disk, so all data lives in Neon |
| Not used | Render free Postgres | Expires after 30 days |
| Not used | Fly.io, Koyeb, Hugging Face Docker Spaces | Need a card or a paid plan as of 2026 |

Required work: production Dockerfile, a read-only `demo` auth mode with seeded synthetic data, rate limiting, CORS for the Pages
origin, and a 'waking the server' state in the UI.
