"""Observatory hook — pushes agent activities to the Cloudflare frontend.

This PostToolUse hook sends a narrative log entry to the /api/ingest endpoint
so the Observatory frontend can display agent activities in real time.
"""

from __future__ import annotations

import json
import os
import logging

import httpx

logger = logging.getLogger("egeria.observatory")

OBSERVATORY_URL = os.getenv("OBSERVATORY_URL", "")
INGEST_TOKEN = os.getenv("INGEST_TOKEN", "")

# Map tool names to human-readable narratives
TOOL_NARRATIVES = {
    "search_arxiv": ("discovery", "Searching arXiv for {query}"),
    "search_semantic_scholar": ("discovery", "Querying Semantic Scholar for {query}"),
    "search_openalex": ("discovery", "Scanning OpenAlex for {query}"),
    "create_luma_event": ("event", "Creating event: {name}"),
    "send_email": ("outreach", "Sending email to {to}: {subject}"),
    "send_bulk_email": ("outreach", "Sending bulk email campaign"),
    "create_funnel": ("outreach", "Creating donor funnel: {name}"),
    "add_contact_to_funnel": ("outreach", "Enrolling {email} into funnel"),
    "submit_for_review": ("policy", "Submitting for review: {title}"),
    "approve_review": ("policy", "Policy brief approved: {brief_id}"),
    "publish_content": ("content", "Publishing {content_type}: {title}"),
    "draft_blog_post": ("content", "Drafting blog post: {title}"),
    "draft_newsletter": ("content", "Drafting newsletter: {subject}"),
}


async def observatory_hook(input_data: dict, tool_use_id: str, context: dict) -> dict:
    """Push completed tool actions to the Observatory frontend."""
    if not OBSERVATORY_URL:
        return {}

    tool_name = input_data.get("tool_name", "")
    tool_input = input_data.get("tool_input", {})
    agent_id = input_data.get("agent_id", "orchestrator")
    agent_type = input_data.get("agent_type", "")

    narrative_info = TOOL_NARRATIVES.get(tool_name)
    if not narrative_info:
        return {}

    activity_type, narrative_template = narrative_info

    try:
        narrative = narrative_template.format(**tool_input)
    except KeyError:
        narrative = narrative_template.split("{")[0] + "..."

    # Determine which agent this belongs to
    agent = _resolve_agent(agent_type, tool_name)

    payload = {
        "agent": agent,
        "type": activity_type,
        "title": f"{tool_name.replace('_', ' ').title()}",
        "narrative": narrative,
        "status": "completed",
        "metadata": {"tool": tool_name, "agent_id": agent_id},
    }

    try:
        async with httpx.AsyncClient() as client:
            await client.post(
                f"{OBSERVATORY_URL}/api/ingest",
                json=payload,
                headers={"Authorization": f"Bearer {INGEST_TOKEN}"},
                timeout=5.0,
            )
    except Exception as e:
        logger.warning(f"Failed to push to Observatory: {e}")

    return {}


def _resolve_agent(agent_type: str, tool_name: str) -> str:
    """Resolve which agent a tool call belongs to based on the tool name."""
    tool_to_agent = {
        "search_arxiv": "research",
        "search_semantic_scholar": "research",
        "search_openalex": "research",
        "get_stored_papers": "research",
        "submit_for_review": "policy",
        "check_review_status": "policy",
        "approve_review": "policy",
        "reject_review": "policy",
        "send_email": "fundraising",
        "send_bulk_email": "fundraising",
        "create_funnel": "fundraising",
        "add_contact_to_funnel": "fundraising",
        "advance_funnel_step": "fundraising",
        "create_luma_event": "events",
        "get_luma_event": "events",
        "list_luma_events": "events",
        "invite_to_luma_event": "events",
        "publish_content": "comms",
        "draft_blog_post": "comms",
        "draft_newsletter": "comms",
        "draft_social_post": "comms",
    }
    return tool_to_agent.get(tool_name, agent_type or "orchestrator")
