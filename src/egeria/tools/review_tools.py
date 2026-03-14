"""Human review gate tools MCP server — for policy briefs only."""

from __future__ import annotations

import json
import uuid
from datetime import datetime

from claude_agent_sdk import tool, create_sdk_mcp_server

from egeria.config import config
from egeria.models.policy_brief import PolicyBrief, ReviewStatus
from egeria.store.db import Database


def _get_db() -> Database:
    return Database(config.db_path)


@tool(
    "submit_for_review",
    "Submit a policy brief for human review. Returns a review ID to track approval status.",
    {
        "title": str,
        "summary": str,
        "body": str,
        "source_paper_ids": list,
    },
)
async def submit_for_review(args: dict) -> dict:
    brief_id = f"policy:{uuid.uuid4().hex[:12]}"
    brief = PolicyBrief(
        id=brief_id,
        title=args["title"],
        summary=args.get("summary", ""),
        body=args.get("body", ""),
        source_paper_ids=args.get("source_paper_ids", []),
        status=ReviewStatus.PENDING_REVIEW,
    )

    db = _get_db()
    try:
        db.upsert_policy_brief(brief)
    finally:
        db.close()

    return {
        "content": [
            {
                "type": "text",
                "text": json.dumps(
                    {
                        "brief_id": brief_id,
                        "status": "pending_review",
                        "message": f"Policy brief '{args['title']}' submitted for human review.",
                    }
                ),
            }
        ]
    }


@tool(
    "check_review_status",
    "Check the review status of a policy brief.",
    {"brief_id": str},
)
async def check_review_status(args: dict) -> dict:
    db = _get_db()
    try:
        brief = db.get_policy_brief(args["brief_id"])
    finally:
        db.close()

    if not brief:
        return {"content": [{"type": "text", "text": f"Policy brief {args['brief_id']} not found."}]}

    return {
        "content": [
            {
                "type": "text",
                "text": json.dumps(
                    {
                        "brief_id": brief.id,
                        "title": brief.title,
                        "status": brief.status.value,
                        "reviewer_notes": brief.reviewer_notes,
                        "reviewed_at": brief.reviewed_at.isoformat() if brief.reviewed_at else None,
                    },
                    default=str,
                ),
            }
        ]
    }


@tool(
    "approve_review",
    "Approve a policy brief for publication (human action).",
    {"brief_id": str, "reviewer_notes": str},
)
async def approve_review(args: dict) -> dict:
    db = _get_db()
    try:
        brief = db.get_policy_brief(args["brief_id"])
        if not brief:
            return {"content": [{"type": "text", "text": f"Policy brief {args['brief_id']} not found."}]}

        brief.status = ReviewStatus.APPROVED
        brief.reviewer_notes = args.get("reviewer_notes", "")
        brief.reviewed_at = datetime.utcnow()
        db.upsert_policy_brief(brief)
    finally:
        db.close()

    return {
        "content": [
            {
                "type": "text",
                "text": f"Policy brief '{brief.title}' APPROVED for publication.",
            }
        ]
    }


@tool(
    "reject_review",
    "Reject a policy brief with feedback (human action).",
    {"brief_id": str, "reviewer_notes": str},
)
async def reject_review(args: dict) -> dict:
    db = _get_db()
    try:
        brief = db.get_policy_brief(args["brief_id"])
        if not brief:
            return {"content": [{"type": "text", "text": f"Policy brief {args['brief_id']} not found."}]}

        brief.status = ReviewStatus.REJECTED
        brief.reviewer_notes = args.get("reviewer_notes", "")
        brief.reviewed_at = datetime.utcnow()
        db.upsert_policy_brief(brief)
    finally:
        db.close()

    return {
        "content": [
            {
                "type": "text",
                "text": f"Policy brief '{brief.title}' REJECTED. Notes: {brief.reviewer_notes}",
            }
        ]
    }


@tool(
    "list_pending_reviews",
    "List all policy briefs awaiting human review.",
    {},
)
async def list_pending_reviews(args: dict) -> dict:
    db = _get_db()
    try:
        briefs = db.list_policy_briefs(status="pending_review")
    finally:
        db.close()

    return {
        "content": [
            {
                "type": "text",
                "text": json.dumps(
                    [
                        {"id": b.id, "title": b.title, "summary": b.summary, "created_at": b.created_at.isoformat() if isinstance(b.created_at, datetime) else b.created_at}
                        for b in briefs
                    ],
                    default=str,
                ),
            }
        ]
    }


review_tools_server = create_sdk_mcp_server(
    "review-tools",
    tools=[submit_for_review, check_review_status, approve_review, reject_review, list_pending_reviews],
)
