"""Donor capture funnel management tools MCP server."""

from __future__ import annotations

import json
import uuid

from claude_agent_sdk import tool, create_sdk_mcp_server

from egeria.config import config
from egeria.store.db import Database


def _get_db() -> Database:
    return Database(config.db_path)


@tool(
    "create_funnel",
    "Create a new donor capture funnel with named steps and a trigger.",
    {
        "name": str,
        "trigger": str,
        "steps": list,
        "donation_ask": str,
    },
)
async def create_funnel(args: dict) -> dict:
    funnel_id = f"funnel:{uuid.uuid4().hex[:12]}"
    db = _get_db()
    try:
        db.create_funnel(
            funnel_id=funnel_id,
            name=args["name"],
            trigger=args.get("trigger", ""),
            steps=args.get("steps", []),
            donation_ask=args.get("donation_ask", ""),
        )
        funnel = db.get_funnel(funnel_id)
    finally:
        db.close()

    return {"content": [{"type": "text", "text": json.dumps(funnel, default=str)}]}


@tool(
    "list_funnels",
    "List all active donor funnels.",
    {},
)
async def list_funnels(args: dict) -> dict:
    db = _get_db()
    try:
        funnels = db.list_funnels()
    finally:
        db.close()
    return {"content": [{"type": "text", "text": json.dumps(funnels, default=str)}]}


@tool(
    "get_funnel_metrics",
    "Get conversion rates, enrollment counts, and step distribution for a funnel.",
    {"funnel_id": str},
)
async def get_funnel_metrics(args: dict) -> dict:
    db = _get_db()
    try:
        funnel = db.get_funnel(args["funnel_id"])
        if not funnel:
            return {"content": [{"type": "text", "text": "Funnel not found."}]}
        enrollments = db.get_funnel_enrollments(args["funnel_id"])
    finally:
        db.close()

    steps = funnel.get("steps", [])
    total = len(enrollments)
    step_counts: dict[int, int] = {}
    for e in enrollments:
        step = e.get("current_step", 0)
        step_counts[step] = step_counts.get(step, 0) + 1

    metrics = {
        "funnel_id": args["funnel_id"],
        "funnel_name": funnel.get("name", ""),
        "total_enrolled": total,
        "steps": [
            {
                "step_index": i,
                "label": s.get("label", f"Step {i}") if isinstance(s, dict) else str(s),
                "contacts_at_step": step_counts.get(i, 0),
            }
            for i, s in enumerate(steps)
        ],
        "completed": step_counts.get(len(steps), 0),
    }
    return {"content": [{"type": "text", "text": json.dumps(metrics, default=str)}]}


@tool(
    "add_contact_to_funnel",
    "Enroll a contact (by email) into a specific funnel.",
    {"email": str, "name": str, "funnel_id": str, "source": str},
)
async def add_contact_to_funnel(args: dict) -> dict:
    db = _get_db()
    try:
        db.upsert_contact(
            email=args["email"],
            name=args.get("name", ""),
            source=args.get("source", "funnel"),
        )
        db.add_contact_to_funnel(email=args["email"], funnel_id=args["funnel_id"])
    finally:
        db.close()

    return {
        "content": [
            {
                "type": "text",
                "text": f"Contact {args['email']} enrolled in funnel {args['funnel_id']}.",
            }
        ]
    }


@tool(
    "advance_funnel_step",
    "Move a contact to the next step in their funnel.",
    {"email": str, "funnel_id": str},
)
async def advance_funnel_step(args: dict) -> dict:
    db = _get_db()
    try:
        new_step = db.advance_funnel_step(email=args["email"], funnel_id=args["funnel_id"])
    finally:
        db.close()

    return {
        "content": [
            {
                "type": "text",
                "text": f"Contact {args['email']} advanced to step {new_step} in funnel {args['funnel_id']}.",
            }
        ]
    }


funnel_tools_server = create_sdk_mcp_server(
    "funnel-tools",
    tools=[create_funnel, list_funnels, get_funnel_metrics, add_contact_to_funnel, advance_funnel_step],
)
