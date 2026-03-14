"""Audit hook — logs all tool calls for transparency and compliance."""

from __future__ import annotations

import json
import logging
from datetime import datetime

logger = logging.getLogger("egeria.audit")

LOG_FILE = "egeria_audit.log"

# Set up file handler
_handler = logging.FileHandler(LOG_FILE)
_handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
logger.addHandler(_handler)
logger.setLevel(logging.INFO)


async def audit_pre_tool(input_data: dict, tool_use_id: str, context: dict) -> dict:
    """Log every tool call before execution."""
    tool_name = input_data.get("tool_name", "unknown")
    agent_id = input_data.get("agent_id", "main")
    agent_type = input_data.get("agent_type", "unknown")
    tool_input = input_data.get("tool_input", {})

    logger.info(
        json.dumps(
            {
                "event": "pre_tool_use",
                "tool": tool_name,
                "agent_id": agent_id,
                "agent_type": agent_type,
                "tool_use_id": tool_use_id,
                "input_summary": _summarize_input(tool_input),
                "timestamp": datetime.utcnow().isoformat(),
            }
        )
    )
    return {}


async def audit_post_tool(input_data: dict, tool_use_id: str, context: dict) -> dict:
    """Log every tool call after execution."""
    tool_name = input_data.get("tool_name", "unknown")
    agent_id = input_data.get("agent_id", "main")

    logger.info(
        json.dumps(
            {
                "event": "post_tool_use",
                "tool": tool_name,
                "agent_id": agent_id,
                "tool_use_id": tool_use_id,
                "timestamp": datetime.utcnow().isoformat(),
            }
        )
    )
    return {}


def _summarize_input(tool_input: dict) -> str:
    """Create a brief summary of tool input for the log (avoid logging sensitive data)."""
    summary = {}
    for key, value in tool_input.items():
        if isinstance(value, str) and len(value) > 200:
            summary[key] = value[:200] + "..."
        elif key in ("body_html", "body", "body_text"):
            summary[key] = f"[{len(str(value))} chars]"
        else:
            summary[key] = value
    return json.dumps(summary, default=str)
