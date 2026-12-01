# ADR 0002: Identity and workspace scoping (Milestone 1)

- Status: accepted
- Date: 2026-11-29
- Builds on: ADR 0001 (D1, D2)

## Decisions

1. **Workspace is the tenant.** `conversations`, `messages` and `activity_events` carry `workspace_id`. Migration 0002 moves
   existing rows into one personal workspace owned by a built-in local user (`local@contextos.invalid`).
2. **The database enforces message ownership.** `messages` reference conversations through the composite key
   `(workspace_id, conversation_id)`. A message in a different workspace than its conversation cannot be stored.
3. **A `Principal` is passed to every service.** It carries user, workspace, scopes and actor (`user` or `token`). Services
   filter by `principal.workspace_id`. A resource in another workspace is reported as **404, not 403**, so existence does not leak.
4. **Two authentication modes** (`AUTH_MODE`):
   - `local` (default): requests with no credentials run as the local user. Single-user development only.
   - `token`: every request needs `Authorization: Bearer <token>`.
   In both modes a presented credential must be valid. A bad one never falls back to anonymous.
5. **Personal access tokens.** Random, shown once, stored as a SHA-256 hash plus a display prefix. Scopes: `memory:read`,
   `memory:write`. Tokens can never hold `tokens:manage`, so a leaked token cannot mint more tokens. Tokens can expire and be revoked, and stop
   working if their user is disabled.
6. **Audit log.** Token lifecycle, conversation creation, and every *token* read are recorded (actor, action, resource), never
   content. The user's own UI reads are not audited per request.

## Deliberately deferred

- **PostgreSQL row-level security.** It needs a per-transaction workspace setting, `FORCE ROW LEVEL SECURITY` for the owning role, a
  PostgreSQL-backed test job, and care around migrations that touch data. It will be its own step, as defense in depth on top of the
  service-level scoping and tests added here.
- **Sessions and login for the web app** (D2 stage two), and OAuth for remote MCP (stage four).
- **Token management UI.** Tokens are managed through the API for now.

## Consequences

- Every new owned table must have `workspace_id` and a cross-workspace test.
- `AUTH_MODE=local` must never be exposed to a network. The app logs a warning at startup in that mode.
