"""Review gate hook — blocks policy content from publishing without approval.

This is a PreToolUse hook that intercepts `publish_content` calls and blocks
publication when the content_type is "policy" and the brief hasn't been approved.
"""

from __future__ import annotations

import json
import logging

from egeria.config import config
from egeria.store.db import Database

logger = logging.getLogger("egeria.review_gate")


async def review_gate_hook(input_data: dict, tool_use_id: str, context: dict) -> dict:
    """Block publish_content for policy content unless the brief is approved.

    This hook only activates for the `publish_content` tool when content_type is "policy".
    Research and comms content passes through without restriction.
    """
    tool_name = input_data.get("tool_name", "")
    if tool_name != "publish_content":
        return {}

    tool_input = input_data.get("tool_input", {})
    content_type = tool_input.get("content_type", "")

    if content_type != "policy":
        return {}

    policy_brief_id = tool_input.get("policy_brief_id")
    if not policy_brief_id:
        return {
            "decision": "block",
            "reason": "Policy content requires a policy_brief_id that has been approved via the review process.",
        }

    db = Database(config.db_path)
    try:
        brief = db.get_policy_brief(policy_brief_id)
    finally:
        db.close()

    if not brief:
        return {
            "decision": "block",
            "reason": f"Policy brief {policy_brief_id} not found.",
        }

    if brief.status.value != "approved":
        return {
            "decision": "block",
            "reason": f"Policy brief '{brief.title}' has status '{brief.status.value}'. It must be approved before publishing.",
        }

    logger.info(f"Review gate: allowing publication of approved policy brief {policy_brief_id}")
    return {}
