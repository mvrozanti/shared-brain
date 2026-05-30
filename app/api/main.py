"""FastAPI app. Routes are skeletons — fill per PLAN.md MVP scope."""

import os
from contextlib import asynccontextmanager

import psycopg
from fastapi import FastAPI, HTTPException
from psycopg_pool import AsyncConnectionPool
from pydantic import BaseModel

DATABASE_URL = os.environ["DATABASE_URL"]

pool: AsyncConnectionPool | None = None


@asynccontextmanager
async def lifespan(_: FastAPI):
    global pool
    pool = AsyncConnectionPool(DATABASE_URL, open=False)
    await pool.open()
    yield
    await pool.close()


app = FastAPI(lifespan=lifespan)


class IdeaIn(BaseModel):
    space_id: str
    author_id: str
    title: str
    body: str


@app.get("/health")
async def health():
    async with pool.connection() as c:  # type: ignore[union-attr]
        await c.execute("SELECT 1")
    return {"ok": True}


@app.post("/ideas")
async def create_idea(i: IdeaIn):
    async with pool.connection() as c:  # type: ignore[union-attr]
        row = await (await c.execute(
            "INSERT INTO idea (space_id, author_id, title, body) "
            "VALUES (%s,%s,%s,%s) RETURNING id",
            (i.space_id, i.author_id, i.title, i.body),
        )).fetchone()
    return {"id": row[0]}


@app.get("/spaces/{space_id}/ideas")
async def list_ideas(space_id: str):
    async with pool.connection() as c:  # type: ignore[union-attr]
        rows = await (await c.execute(
            "SELECT id, title, body, status, created_at FROM idea "
            "WHERE space_id=%s ORDER BY created_at DESC LIMIT 200",
            (space_id,),
        )).fetchall()
    return [
        {"id": r[0], "title": r[1], "body": r[2], "status": r[3], "created_at": r[4]}
        for r in rows
    ]


@app.post("/spaces/{space_id}/ai/{mode}")
async def run_ai(space_id: str, mode: str, query: dict):
    from app.ai.anthropic_client import run_mode

    async with pool.connection() as c:  # type: ignore[union-attr]
        rows = await (await c.execute(
            "SELECT id, title, body FROM idea WHERE space_id=%s "
            "ORDER BY created_at DESC LIMIT 500",
            (space_id,),
        )).fetchall()
    dump = "\n\n".join(f"[{r[0]}] {r[1]}\n{r[2]}" for r in rows)
    result = run_mode(mode, dump, query.get("q", ""))

    async with pool.connection() as c:  # type: ignore[union-attr]
        await c.execute(
            "INSERT INTO ai_output (space_id, mode, prompt_version, model, "
            "input_ids, body, citations, thinking) VALUES "
            "(%s,%s,%s,%s,%s,%s,%s,%s)",
            (
                space_id, result.mode, result.prompt_version, result.model,
                psycopg.types.json.Jsonb([r[0] for r in rows]),
                psycopg.types.json.Jsonb(result.tool_args),
                psycopg.types.json.Jsonb(result.citations),
                result.thinking,
            ),
        )
    return {
        "body": result.tool_args,
        "citations": result.citations,
        "cache_read_tokens": result.cache_read_tokens,
    }
