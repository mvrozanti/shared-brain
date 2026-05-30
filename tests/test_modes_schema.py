"""Static contract: every mode points to a tool that exists in TOOLS."""

from app.ai.prompts import MODES
from app.ai.tools import TOOLS


def test_every_mode_has_tool():
    for name, contract in MODES.items():
        assert contract.tool in TOOLS, f"mode {name} references missing tool {contract.tool}"


def test_every_tool_has_required_input_schema():
    for tool_name, tool in TOOLS.items():
        assert tool["input_schema"]["type"] == "object"
        assert "properties" in tool["input_schema"]
        assert tool["input_schema"].get("required"), f"{tool_name} has no required fields"
