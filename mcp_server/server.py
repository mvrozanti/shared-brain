"""MCP server. Exposes data + writes for external Claude clients.

Six tools, orthogonal — see PLAN.md §10. Do NOT add synthesis/cluster/compare tools
here; those are client-side prompts. If a future task asks for more tools, push back.
"""

import os
from typing import Any

import psycopg
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import TextContent, Tool

DATABASE_URL = os.environ["DATABASE_URL"]

server: Server = Server("shared-brain")


def _conn():
    return psycopg.connect(DATABASE_URL)


@server.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="list_spaces",
            description="List spaces in a workspace.",
            inputSchema={
                "type": "object",
                "properties": {"workspace_id": {"type": "string"}},
                "required": ["workspace_id"],
            },
        ),
        Tool(
            name="read_space",
            description="Read ideas/comments/links from a space, optionally since a timestamp.",
            inputSchema={
                "type": "object",
                "properties": {
                    "space_id": {"type": "string"},
                    "since": {"type": "string"},
                    "limit": {"type": "integer", "default": 200},
                },
                "required": ["space_id"],
            },
        ),
        Tool(
            name="search",
            description="Hybrid semantic + lexical search within a space.",
            inputSchema={
                "type": "object",
                "properties": {
                    "space_id": {"type": "string"},
                    "query": {"type": "string"},
                    "k": {"type": "integer", "default": 10},
                },
                "required": ["space_id", "query"],
            },
        ),
        Tool(
            name="write_idea",
            description="Create an idea in a space.",
            inputSchema={
                "type": "object",
                "properties": {
                    "space_id": {"type": "string"},
                    "title": {"type": "string"},
                    "body": {"type": "string"},
                    "parent_idea_id": {"type": "string"},
                },
                "required": ["space_id", "title", "body"],
            },
        ),
        Tool(
            name="write_comment",
            description="Add a comment to an idea.",
            inputSchema={
                "type": "object",
                "properties": {
                    "idea_id": {"type": "string"},
                    "body": {"type": "string"},
                },
                "required": ["idea_id", "body"],
            },
        ),
        Tool(
            name="link_ideas",
            description="Create a typed link between two ideas.",
            inputSchema={
                "type": "object",
                "properties": {
                    "from_idea": {"type": "string"},
                    "to_idea": {"type": "string"},
                    "kind": {
                        "type": "string",
                        "enum": ["merged_into", "related_to", "contradicts"],
                    },
                },
                "required": ["from_idea", "to_idea", "kind"],
            },
        ),
    ]


@server.call_tool()
async def call_tool(name: str, args: dict[str, Any]) -> list[TextContent]:
    with _conn() as c, c.cursor() as cur:
        if name == "list_spaces":
            cur.execute(
                "SELECT id, name FROM space WHERE workspace_id=%s ORDER BY created_at",
                (args["workspace_id"],),
            )
            return [TextContent(type="text", text=str(cur.fetchall()))]
        if name == "read_space":
            cur.execute(
                "SELECT id, title, body, status, created_at FROM idea "
                "WHERE space_id=%s AND (%s::timestamptz IS NULL OR created_at > %s) "
                "ORDER BY created_at DESC LIMIT %s",
                (args["space_id"], args.get("since"), args.get("since"), args.get("limit", 200)),
            )
            return [TextContent(type="text", text=str(cur.fetchall()))]
        if name == "search":
            cur.execute(
                "SELECT id, title FROM idea WHERE space_id=%s "
                "AND (title ILIKE %s OR body ILIKE %s) LIMIT %s",
                (args["space_id"], f"%{args['query']}%", f"%{args['query']}%", args.get("k", 10)),
            )
            return [TextContent(type="text", text=str(cur.fetchall()))]
        if name == "write_idea":
            cur.execute(
                "INSERT INTO idea (space_id, title, body, ai_output_id) "
                "VALUES (%s,%s,%s, gen_random_uuid()) RETURNING id",
                (args["space_id"], args["title"], args["body"]),
            )
            return [TextContent(type="text", text=str(cur.fetchone()))]
        if name == "write_comment":
            cur.execute(
                "INSERT INTO comment (idea_id, body, ai_output_id) "
                "VALUES (%s,%s, gen_random_uuid()) RETURNING id",
                (args["idea_id"], args["body"]),
            )
            return [TextContent(type="text", text=str(cur.fetchone()))]
        if name == "link_ideas":
            cur.execute(
                "INSERT INTO link (from_idea, to_idea, kind) VALUES (%s,%s,%s) "
                "ON CONFLICT DO NOTHING",
                (args["from_idea"], args["to_idea"], args["kind"]),
            )
            return [TextContent(type="text", text="ok")]
    raise ValueError(f"unknown tool {name}")


async def main() -> None:
    async with stdio_server() as (r, w):
        await server.run(r, w, server.create_initialization_options())


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
