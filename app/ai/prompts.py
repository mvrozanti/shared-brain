"""Per-mode AI contracts. Each mode has trigger, inputs, output tool, model, thinking budget.

Contracts are the binding spec — `app/ai/anthropic_client.py` reads from here.
Adding a mode = adding an entry + a tool schema in `tools.py` + a test.
"""

from dataclasses import dataclass
from typing import Literal

PROMPT_VERSION = "2026-05-29.1"

Model = Literal[
    "claude-haiku-4-5-20251001",
    "claude-sonnet-4-6",
    "claude-opus-4-7",
]


@dataclass(frozen=True)
class ModeContract:
    name: str
    model: Model
    tool: str
    thinking_budget: int
    system: str


SUMMARIZE = ModeContract(
    name="summarize_space",
    model="claude-sonnet-4-6",
    tool="emit_summary",
    thinking_budget=0,
    system=(
        "You summarize a brainstorm space. Use only ideas and comments in the supplied context. "
        "Every claim that references a prior idea must include its id. "
        "Return via the emit_summary tool. No prose outside the tool call."
    ),
)

FIND_RELATED = ModeContract(
    name="find_related",
    model="claude-haiku-4-5-20251001",
    tool="emit_related",
    thinking_budget=0,
    system=(
        "Given a target idea and a set of candidate ideas (already filtered by embedding similarity), "
        "rank the truly relevant ones and explain the relation in one short clause per item. "
        "An empty result is valid. Do not invent ideas not in the candidate set."
    ),
)

SYNTHESIZE = ModeContract(
    name="synthesize",
    model="claude-sonnet-4-6",
    tool="emit_synthesis",
    thinking_budget=3000,
    system=(
        "Combine the selected ideas into a single coherent proposal. "
        "Preserve disagreements rather than averaging them away. "
        "Cite every source idea by id."
    ),
)

CRITIQUE = ModeContract(
    name="critique",
    model="claude-sonnet-4-6",
    tool="emit_critique",
    thinking_budget=2000,
    system=(
        "Identify weak assumptions, missing evidence, and likely failure modes in the supplied ideas. "
        "Be specific. Tie each criticism to an idea id."
    ),
)


MODES: dict[str, ModeContract] = {
    m.name: m for m in (SUMMARIZE, FIND_RELATED, SYNTHESIZE, CRITIQUE)
}
