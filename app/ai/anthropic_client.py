"""Anthropic client wrapper. Enforces prompt caching, tool-use, citation capture.

Do not call the SDK directly elsewhere — go through `run_mode()` so the cache
contract and tool-use contract stay intact.
"""

import os
from dataclasses import dataclass
from typing import Any

from anthropic import Anthropic

from .prompts import MODES, PROMPT_VERSION, ModeContract
from .tools import TOOLS

_client = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])


@dataclass
class ModeResult:
    mode: str
    model: str
    prompt_version: str
    tool_args: dict[str, Any]
    citations: list[dict[str, Any]]
    thinking: str | None
    cache_read_tokens: int
    cache_creation_tokens: int


def _space_context_block(space_dump: str) -> dict[str, Any]:
    return {
        "type": "text",
        "text": space_dump,
        "cache_control": {"type": "ephemeral"},
    }


def run_mode(mode_name: str, space_dump: str, user_query: str) -> ModeResult:
    contract: ModeContract = MODES[mode_name]
    tool = TOOLS[contract.tool]

    kwargs: dict[str, Any] = {
        "model": contract.model,
        "max_tokens": 4096,
        "system": contract.system,
        "tools": [tool],
        "tool_choice": {"type": "tool", "name": tool["name"]},
        "messages": [
            {
                "role": "user",
                "content": [
                    _space_context_block(space_dump),
                    {"type": "text", "text": user_query},
                ],
            }
        ],
    }
    if contract.thinking_budget > 0:
        kwargs["thinking"] = {"type": "enabled", "budget_tokens": contract.thinking_budget}

    resp = _client.messages.create(**kwargs)

    tool_args: dict[str, Any] = {}
    thinking_text: str | None = None
    citations: list[dict[str, Any]] = []
    for block in resp.content:
        if block.type == "tool_use" and block.name == tool["name"]:
            tool_args = block.input  # type: ignore[assignment]
        elif block.type == "thinking":
            thinking_text = block.thinking
        elif block.type == "text" and getattr(block, "citations", None):
            citations.extend(c.model_dump() for c in block.citations)

    if not tool_args:
        raise RuntimeError(f"mode {mode_name} did not emit tool call")

    u = resp.usage
    return ModeResult(
        mode=contract.name,
        model=contract.model,
        prompt_version=PROMPT_VERSION,
        tool_args=tool_args,
        citations=citations,
        thinking=thinking_text,
        cache_read_tokens=getattr(u, "cache_read_input_tokens", 0) or 0,
        cache_creation_tokens=getattr(u, "cache_creation_input_tokens", 0) or 0,
    )
