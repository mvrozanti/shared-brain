# shared-brain

AI-facilitated group brainstorm tool. Anthropic API in-app + MCP server for external Claude clients.

This repo is maintained by LLM agents. Start with `AGENTS.md`, then `PLAN.md`.

## Run

```
docker compose up
```

App at `http://localhost:8000`. MCP server at `localhost:8001` (stdio for desktop clients via `mcp_server/launcher.sh`).

## Env

- `ANTHROPIC_API_KEY` — required for AI features
- `VOYAGE_API_KEY` — required for embeddings
- `DATABASE_URL` — defaults to compose-internal `postgres://...`
