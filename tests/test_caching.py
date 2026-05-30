"""Prompt-cache contract: second call in same space must report cache_read_input_tokens > 0.

Skipped unless ANTHROPIC_API_KEY is set. Hits the real API on purpose.
"""

import os

import pytest

pytestmark = pytest.mark.skipif(
    not os.environ.get("ANTHROPIC_API_KEY"),
    reason="needs ANTHROPIC_API_KEY",
)


def test_summarize_caches_space_context():
    from app.ai.anthropic_client import run_mode

    space_dump = "[abc] alpha\nfirst idea body\n\n" * 200
    r1 = run_mode("summarize_space", space_dump, "summarize")
    r2 = run_mode("summarize_space", space_dump, "summarize again")

    assert r1.tool_args
    assert r2.tool_args
    assert r2.cache_read_tokens > 0, (
        f"expected cache hit on r2, got cache_read={r2.cache_read_tokens}, "
        f"cache_creation={r2.cache_creation_tokens}"
    )
