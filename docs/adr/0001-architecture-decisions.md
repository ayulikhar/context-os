# ADR 0001: Architecture decisions for the memory layer and multi-model workspace

- Status: accepted
- Date: 2026-11-29
- Source: the ContextOS architecture and roadmap design document

These decisions are recorded as accepted. Each can be superseded by a later ADR.

| ID | Decision | Why | Consequence |
|---|---|---|---|
| D1 | Every owned record is scoped to a **workspace** from migration 0002. Each user gets one personal workspace. | Retrofitting tenancy later is a rewrite and a leak risk. Chunks, keys, usage and MCP tokens all inherit it. | Every service call takes a `Principal`. Cross-workspace access tests are mandatory. |
| D2 | Auth stages: local principal, then cookie sessions, then personal access tokens, then OAuth for remote MCP. No public deployment before sessions exist. | Delivers value early without exposing personal data. | Hosting is gated on authentication work. |
| D3 | Development database is PostgreSQL with pgvector in **Docker Compose** (host port 5433). | The native Windows install has no pgvector. Building it needs a C++ toolchain. | Docker Desktop is a development prerequisite. CI uses the same image. |
| D4 | Embeddings sit behind a provider interface. API embedding first; a local model is added if a spike finds working wheels. | Avoids blocking on ML packages. Keeps a no-key option open. | `EmbeddingProvider` abstraction in Milestone 3. |
| D5 | The project is pinned to **Python 3.12** (3.13 accepted). | Machine-learning wheels lag new Python releases. | `.python-version`, CI on 3.12, `scripts/doctor.ps1` checks it. |
| D6 | Native chats live in separate `chat_*` tables and are optionally projected into `conversations` ('memorize'). | Native sessions need streaming status and run records. Imports never do. Provenance stays clear. | Two write paths into memory, one retrieval path. |
| D7 | Message branches are stored losslessly with a parent pointer and an active-path flag. | ChatGPT exports are trees. Linear storage would drop data. | `position` is set only on the active path. |
| D8 | Background work uses a PostgreSQL-backed `jobs` table and a worker process. No Redis or Celery. | One less moving part. Enough for personal scale. | Revisit if volume demands it. |
| D9 | Provider integrations are a thin in-house interface over the official SDKs. Not LiteLLM or LangChain. | Visible streaming and usage details. Small, legible code. | One adapter file per provider. |
| D10 | MCP: stdio with a token first. Streamable HTTP and OAuth arrive with deployment. SDK major version pinned. A compatibility spike precedes details. | The MCP spec and Python SDK changed in July 2026. Remote connectors need public HTTPS. | SDK usage is isolated in `app/mcp/server.py`. |
| D11 | Knowledge extraction is off by default, uses only the user's chosen model, and requires verified evidence for every fact. | It sends conversation text to a provider and can hallucinate. | Quote verification and a review queue are required features. |
| D12 | Roadmap order: a read-only stdio MCP server (Milestone 3.5) comes after retrieval and before the chat workspace. | Small effort, early proof of 'one core, two doors'. | MCP v0 depends on Milestones 1 and 3. |
