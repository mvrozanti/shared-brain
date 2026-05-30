# shared-brain — Plan

## Context
AI-facilitated group brainstorm tool built around Anthropic API (in-app) + MCP server (external Claude clients reach in). Originated as a critique of an over-broad ChatGPT design; this file is the corrected plan and the source of truth. All agents read this before editing.

---

## Why this exists (what ChatGPT's original plan got wrong)

### 1. MCP role was architecturally confused
Original plan placed MCP between the app and "the AI" as a generic RAG layer. MCP is a **client-side protocol** — it lets an LLM *client* (Claude Desktop, Claude Code) reach into external systems. Not a backend pattern for a hosted multi-user webapp.

**Fix:** two distinct surfaces.
- **In-app AI** (facilitator, summarizer, synthesizer): plain server-side Anthropic API calls. No MCP. Tools are normal function calls against Postgres/pgvector.
- **MCP server**: separate, optional. Lets a *user's own* Claude client reach into their workspace from outside the web UI.

### 2. Stack was over-built for the stated MVP
Original: Next.js + Node/Python + Postgres + pgvector + OpenSearch + S3 + workers + Docker Compose + cloud mode. MVP is post idea, comment, vote, summarize.

**Fix:** single backend service + Postgres (with pgvector, no separate vector store) + local filesystem for attachments + SSE for live updates. No worker queue until enrichment exists. No S3 until self-host story matters. 2-container compose.

### 3. "Smart AI behavior" was wishlist, not spec
"Warn when group going in circles," "separate speculation from evidence," "remember context" — no triggers, inputs, outputs, eval criteria.

**Fix — each mode has a contract:**
- **Trigger:** explicit button OR scheduled OR detector with threshold.
- **Inputs:** which DB rows, which embeddings, token budget.
- **Output schema:** JSON via tool-use, with cited idea IDs, confidence, mode.
- **Eval:** thumbs up/down stored per output.

### 4. Feedback loop was hand-waved
"Store feedback so system learns" — learns how?

**Fix:** thumbs-up → few-shot examples table. Thumbs-down → logged for manual prompt iteration. No online learning. No fine-tune in MVP.

### 5. No anti-pattern handling
Real failure modes ignored: AI dominates, hallucinates fake "related" ideas, creepy quiet-user nudging, group anchoring on first AI summary.

**Fix:**
- Hard cap: AI posts only when invoked, else max once per N human messages. Default cap = 0.
- Every AI claim about a prior idea must link to the row; UI strips unlinked claims.
- "Nudge quiet users" cut from MVP; opt-in only when added.
- Summaries collapsed-by-default.

### 6. Permission model too coarse
Owner/Member/Guest/AI with no granularity.

**Fix:** per-space ACL matrix `{read, write, vote, invite, configure_ai} × {owner, member, guest, ai}`. AI never posts as a user. AI rows visually distinct, tagged with model + prompt_version.

### 7. Onboarding asked wrong questions
"Brainstorm style: creative/critical/research" before user has content.

**Fix:** no wizard. Default mode. Mode-switching is per-action ("summarize critically"), not per-workspace.

### 8. Graph view deferred — but it's the differentiator
Without the idea graph this is Notion + a summary button.

**Fix:** minimal version in MVP. Each idea links to 3 nearest neighbors by embedding cosine sim. Force-directed render. No clustering algo yet.

### 9. No data model
Behaviors specified, schema not.

**Fix (MVP schema):**
```sql
workspace(id, name, created_at)
space(id, workspace_id, name, ai_mode, ai_proactivity_cap)
member(id, workspace_id, user_id, role)
idea(id, space_id, author_id NULL, title, body, status, created_at,
     embedding vector(1024), ai_output_id NULL)
comment(id, idea_id, author_id NULL, body, created_at, ai_output_id NULL)
reaction(idea_id, user_id, kind)
link(from_idea, to_idea, kind)  -- merged_into, related_to, contradicts
ai_output(id, space_id, mode, prompt_version, model, input_ids jsonb,
          body jsonb, citations jsonb, created_at)
ai_feedback(ai_output_id, user_id, vote, note)
```
`author_id` nullable + `ai_output_id` set for AI rows. One row type covers both.

### 10. MCP tool list was generic and overlapping
Too many vague tools degrade selection.

**Fix — orthogonal minimum set:**
- `list_spaces(workspace)` (resource)
- `read_space(space_id, since?)` → ideas+comments+links, paginated
- `search(space_id, query, k)` → hybrid semantic + lexical
- `write_idea(space_id, title, body, parent_idea_id?)` → returns id
- `write_comment(idea_id, body)`
- `link_ideas(from, to, kind)`

Synthesis/clustering/comparison are **client-side prompts**, not server tools. MCP exposes data + writes, not cognition.

---

## Claude-specific design choices

1. **Prompt caching.** Space context = cacheable prefix (`cache_control: ephemeral`). User query = uncached suffix. Verify `cache_read_input_tokens > 0` on second call same space.
2. **Tool use for structured output.** Every mode emits JSON via forced tool call. Tool schemas live in `app/ai/tools.py`.
3. **Extended thinking.** Off for summarize (latency). 2-4k budget for synthesize/critique/plan. Thinking summary stored on `ai_output` for trust-signal UI.
4. **Model split.** Haiku 4.5 for tag/dedup/dispatch. Sonnet 4.6 default. Opus 4.7 (1M ctx) for whole-space synthesis — small/medium spaces skip RAG entirely.
5. **MCP server.** Official `mcp` Python SDK. Test against Claude Desktop + Claude Code.
6. **Citations API.** Used for any answer that quotes ideas. Citation list stored on `ai_output`.
7. **Subagents.** Independent ops (cluster/compare/plan) could parallelize. Defer past MVP.

---

## MVP scope

**In:**
- Workspace, spaces, ideas, comments, reactions, tags
- Embedding on idea write (pgvector + Voyage embeddings)
- Hybrid semantic + lexical search
- Three AI actions (button-triggered, citation-required): summarize space, find related to idea, synthesize selected ideas
- Minimal idea graph (3-nearest-neighbor view)
- Invite links, two roles (owner, member)
- Markdown export
- MCP server with 6 tools
- Prompt caching on space context

**Out (explicit):**
- Live sessions, voice, transcripts
- Multiplayer cursors / real-time editing
- AI proactive nudging
- Clustering, contradiction detection, "circles" detection
- Guest role, sub-space privacy
- Cloud-hosted mode
- Notion/Slack/Discord integrations
- Per-user AI perspectives
- Fine-tuning, online learning

---

## Stack

- **Backend:** Python 3.12 + FastAPI. Anthropic SDK first-class. `psycopg[binary]` for pgvector.
- **DB:** Postgres 16 + pgvector + pg_trgm (hybrid search).
- **Frontend:** SvelteKit (smaller surface than Next; revisit if WebSocket SSR matters).
- **Embeddings:** Voyage `voyage-3` (or current best). Local BGE only for offline.
- **MCP server:** separate Python process, official `mcp` SDK, same DB.
- **Deploy:** 2-container `docker-compose.yml` (app, db). `docker compose up`.

---

## Critical files

- `docker-compose.yml`
- `db/schema.sql`
- `app/ai/prompts.py` — mode contracts
- `app/ai/tools.py` — tool-use JSON schemas
- `app/ai/anthropic_client.py` — caching + tool-use + citations
- `app/api/main.py` — FastAPI routes
- `mcp_server/server.py` — 6 tools

---

## Verification

- **Schema:** `psql -f db/schema.sql` clean apply on empty DB.
- **AI contracts:** each mode has a golden-input → expected-JSON-shape test.
- **MCP:** connect Claude Desktop to local MCP server, call each tool, verify auth + pagination.
- **Prompt caching:** `tests/test_caching.py` — second call in same space reports `cache_read_input_tokens > 0`.
- **End-to-end:** create space → post 5 ideas → "summarize" → output cites ≥3 ideas by ID; UI renders them as links.
