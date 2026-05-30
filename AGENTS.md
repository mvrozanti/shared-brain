# AGENTS.md — shared-brain

**Audience: LLM agents.** No humans write code here. Every contributor is a model. Treat this file as the contract.

---

## What this project is

AI-facilitated group brainstorm tool. Small groups create *spaces*, post *ideas*, comment, vote. AI helps: summarize, find related, synthesize selected. Two AI surfaces: in-app (Anthropic API, server-side) and MCP server (user's own Claude client reaches in from outside). Full design and rationale: `PLAN.md`. Read it before editing anything non-trivial.

---

## Hard rules (non-negotiable)

1. **Read `PLAN.md` first.** Then re-check the section relevant to your change. The plan is the source of truth for scope and architecture; if your change contradicts it, update the plan in the same commit or stop and ask.
2. **MVP scope only.** `PLAN.md` lists what is in and what is explicitly out. If your task is not in the "In" list, refuse and surface the conflict.
3. **No new dependencies without justification.** If you add one, write one line in `docs/deps.md` explaining why nothing in the existing stack covered it.
4. **No new files unless required.** Edit existing files when possible. If you must create a file, it must be referenced from another file in the same change.
5. **No comments in code unless the why is non-obvious.** Self-documenting names + small functions. Delete comments you find that only restate what the code does.
6. **No mocks where a real call is cheap.** Tests hit a real Postgres (via `db/schema.sql` + fixtures) and a real Anthropic API call gated by `ANTHROPIC_API_KEY` env. If the key is absent, skip — do not mock.
7. **Citations are mandatory.** Any AI output that references a prior idea/comment must carry the row ID. If you can't make the model emit it, fail the call rather than emit prose without IDs.
8. **Prompt caching always on** for space-context blocks. If you change how context is assembled, verify `cache_read_input_tokens > 0` on the second call in the same space. This is the single biggest cost lever — do not regress it.
9. **Structured output via tool-use.** Every AI mode emits JSON through a tool call (`emit_summary`, `emit_synthesis`, `emit_critique`, etc.). No prose-parsing.
10. **MCP server exposes data + writes, not cognition.** Tools listed in `PLAN.md §10`. Do not add synthesis/clustering tools to the MCP server — those are client-side prompts.
11. **Author nullability rule.** `idea.author_id` is null when the row is AI-generated; `ai_output_id` is set. Never insert AI content with a human `author_id`.
12. **AI posts are visually distinct.** Frontend tags every AI row with model + prompt version pulled from `ai_output`. Do not strip those fields server-side.

---

## How to work on this codebase as an LLM

### Before editing
- Read `PLAN.md` section matching your task.
- Read the file you're about to change in full.
- Search for existing helpers before writing new ones: `Grep` first.

### When making a change
- Smallest diff that satisfies the task.
- Match surrounding style; do not refactor adjacent code "while you're there" unless the task says so.
- Update `PLAN.md` if you change scope, schema, or a contract.

### Before reporting done
- Run the verification block in `PLAN.md`.
- Run `pytest` if the change touches `app/` or `mcp_server/`.
- Confirm prompt-cache hit on second call (`tests/test_caching.py`).

### Commit discipline
- Conventional Commits: `<type>[scope]: <description>`. Imperative, lowercase, no trailing period.
- One coherent change per commit. Do not bundle.
- Body: only when the why isn't obvious from the diff.
- No co-author tags. No "Generated with" footers.

### When to stop and surface
- Task contradicts `PLAN.md` → stop, propose plan edit.
- Required schema change → stop, propose migration.
- Spec ambiguity → stop, write the ambiguity into `docs/open-questions.md` and surface.
- A test you didn't touch starts failing → stop. Do not "fix" by editing the test.

---

## Layout

```
PLAN.md              source of truth — scope, schema, AI contracts, MCP tools
AGENTS.md            this file
docker-compose.yml   app + db, two containers, `docker compose up`
db/schema.sql        canonical schema; rewritten not migrated until first user
app/api/             FastAPI: routes for spaces/ideas/comments/reactions
app/ai/              Anthropic client + per-mode prompts + tool definitions
mcp_server/          MCP server (Python SDK), 6 tools, same DB
web/                 frontend; pick SvelteKit unless decided otherwise
tests/               pytest; real DB, real API when key present
docs/                deps.md, open-questions.md, anything ad-hoc
```

---

## Model + API conventions

- **Default model:** `claude-sonnet-4-6`.
- **Cheap ops** (tag extraction, dedup detection, dispatcher decisions): `claude-haiku-4-5-20251001`.
- **Whole-space synthesis** when space fits in 1M tokens: `claude-opus-4-7` — skip RAG, dump the whole space.
- **Embeddings:** Voyage (`voyage-3` or current best). Fallback BGE-local for offline only; not the default.
- **Extended thinking:** off for summarize, on (2-4k budget) for synthesize/critique/plan.
- **Tool use:** every mode declares its tool in `app/ai/tools.py`; the model is forced to call it (`tool_choice` set).
- **Citations:** use Anthropic citations feature for any answer that quotes ideas. Server stores the citation list on `ai_output`.
- **Cache control:** mark the space-context block with `cache_control: ephemeral`. User query is uncached suffix.

---

## Safety rails on AI behavior

These are product invariants. Do not weaken them to make a test pass.

- AI never posts unprompted unless the space's `ai_proactivity_cap` allows it AND the human-message ratio is satisfied. Default cap = 0 (invoke-only).
- AI never appears as a human user. Always tagged as AI in payload.
- Unlinked claims about prior ideas are dropped server-side before storage.
- "Nudge quiet users" is a feature flag, default off, never auto-enabled.

---

## Per-agent deltas

- **Claude Code / Claude Desktop:** primary development client. Has full repo access. Should run tests itself; do not ask the operator to run them.
- **Other LLMs (Gemini, local models, etc.):** allowed, but must read `PLAN.md` and this file in full before first edit. Pass context via `~/.ai-shared/handoffs/` if mid-task baton-pass is needed.
- **No human reviewers assumed.** Self-review is mandatory: re-read your diff, check against `PLAN.md`, run verification, then commit.

---

## What NOT to do

- Do not add a worker queue, Redis, OpenSearch, S3, or any infra not in `PLAN.md`.
- Do not add user accounts beyond owner/member until MVP ships.
- Do not add "real-time multiplayer," voice, transcripts, or integrations.
- Do not write a wizardy onboarding. Default space, single mode, button to change.
- Do not generate fake "related ideas" — empty result is a valid answer.
- Do not write tutorials, README walkthroughs, or docs the plan didn't ask for.
- Do not delete the `PLAN.md` critique sections. Future agents need the reasoning, not just the conclusions.
