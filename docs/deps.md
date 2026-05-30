# Dependency log

One line per dependency. Why it's here, not what it does.

- `fastapi` — API framework; mature, async, plays well with `psycopg` async.
- `uvicorn[standard]` — ASGI runner for fastapi.
- `psycopg[binary,pool]` — Postgres driver; async + pool, modern psycopg3.
- `pgvector` — pgvector type adapter for psycopg.
- `anthropic` — official SDK; required for prompt caching + tool use + citations.
- `voyageai` — embeddings; Anthropic's recommended pairing.
- `mcp` — official MCP SDK for the server.
- `pydantic` — request/response models for fastapi.
- `sse-starlette` — SSE responses for live UI updates without WebSockets.
