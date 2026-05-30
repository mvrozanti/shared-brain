"""Tool-use schemas. Each mode forces exactly one tool call; we parse the JSON args."""

TOOLS = {
    "emit_summary": {
        "name": "emit_summary",
        "description": "Emit a structured summary of a brainstorm space.",
        "input_schema": {
            "type": "object",
            "properties": {
                "overview": {"type": "string"},
                "themes": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "title": {"type": "string"},
                            "idea_ids": {"type": "array", "items": {"type": "string"}},
                            "note": {"type": "string"},
                        },
                        "required": ["title", "idea_ids"],
                    },
                },
                "open_questions": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["overview", "themes"],
        },
    },
    "emit_related": {
        "name": "emit_related",
        "description": "Rank candidate ideas by relevance to a target idea.",
        "input_schema": {
            "type": "object",
            "properties": {
                "items": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "idea_id": {"type": "string"},
                            "relation": {"type": "string"},
                            "score": {"type": "number"},
                        },
                        "required": ["idea_id", "relation"],
                    },
                }
            },
            "required": ["items"],
        },
    },
    "emit_synthesis": {
        "name": "emit_synthesis",
        "description": "Combine selected ideas into one coherent proposal.",
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "body": {"type": "string"},
                "source_idea_ids": {"type": "array", "items": {"type": "string"}},
                "tensions": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["title", "body", "source_idea_ids"],
        },
    },
    "emit_critique": {
        "name": "emit_critique",
        "description": "Critique ideas for weak assumptions and failure modes.",
        "input_schema": {
            "type": "object",
            "properties": {
                "items": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "idea_id": {"type": "string"},
                            "problem": {"type": "string"},
                            "severity": {"type": "string", "enum": ["low", "med", "high"]},
                        },
                        "required": ["idea_id", "problem", "severity"],
                    },
                }
            },
            "required": ["items"],
        },
    },
}
