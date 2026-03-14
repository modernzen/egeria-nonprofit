"""Publishing tools MCP server — blog posts, newsletters, social media drafts."""

from __future__ import annotations

import json
import uuid
from datetime import datetime

from claude_agent_sdk import tool, create_sdk_mcp_server

from egeria.config import config
from egeria.store.db import Database


def _get_db() -> Database:
    return Database(config.db_path)


@tool(
    "publish_content",
    "Publish content (blog post, newsletter, social media). Research/comms content publishes autonomously. Policy content requires prior review approval.",
    {
        "content_type": str,
        "title": str,
        "body": str,
        "channel": str,
        "tags": list,
        "policy_brief_id": str,
    },
)
async def publish_content(args: dict) -> dict:
    content_type = args.get("content_type", "blog")  # blog, newsletter, social, policy
    title = args.get("title", "")
    body = args.get("body", "")
    channel = args.get("channel", "blog")
    tags = args.get("tags", [])
    policy_brief_id = args.get("policy_brief_id")

    # If this is a policy publication, verify it's approved
    if content_type == "policy" and policy_brief_id:
        db = _get_db()
        try:
            brief = db.get_policy_brief(policy_brief_id)
            if not brief or brief.status.value != "approved":
                return {
                    "content": [
                        {
                            "type": "text",
                            "text": f"ERROR: Policy brief {policy_brief_id} is not approved for publication. Current status: {brief.status.value if brief else 'not found'}",
                        }
                    ]
                }
            brief.status = "published"
            brief.published_at = datetime.utcnow()
            db.upsert_policy_brief(brief)
        finally:
            db.close()

    publication_id = f"pub:{uuid.uuid4().hex[:12]}"
    result = {
        "publication_id": publication_id,
        "content_type": content_type,
        "title": title,
        "channel": channel,
        "tags": tags,
        "published_at": datetime.utcnow().isoformat(),
        "status": "published",
    }

    return {"content": [{"type": "text", "text": json.dumps(result, default=str)}]}


@tool(
    "draft_blog_post",
    "Create a draft blog post for review before publishing.",
    {
        "title": str,
        "body": str,
        "tags": list,
    },
)
async def draft_blog_post(args: dict) -> dict:
    draft_id = f"draft:{uuid.uuid4().hex[:12]}"
    result = {
        "draft_id": draft_id,
        "title": args.get("title", ""),
        "body": args.get("body", ""),
        "tags": args.get("tags", []),
        "status": "draft",
        "created_at": datetime.utcnow().isoformat(),
    }
    return {"content": [{"type": "text", "text": json.dumps(result, default=str)}]}


@tool(
    "draft_newsletter",
    "Create a newsletter draft with sections for research highlights, events, and donation calls.",
    {
        "subject": str,
        "sections": list,
    },
)
async def draft_newsletter(args: dict) -> dict:
    newsletter_id = f"newsletter:{uuid.uuid4().hex[:12]}"
    result = {
        "newsletter_id": newsletter_id,
        "subject": args.get("subject", ""),
        "sections": args.get("sections", []),
        "status": "draft",
        "created_at": datetime.utcnow().isoformat(),
    }
    return {"content": [{"type": "text", "text": json.dumps(result, default=str)}]}


@tool(
    "draft_social_post",
    "Draft a social media post (Twitter/X, LinkedIn, etc.).",
    {
        "platform": str,
        "text": str,
        "link": str,
    },
)
async def draft_social_post(args: dict) -> dict:
    post_id = f"social:{uuid.uuid4().hex[:12]}"
    result = {
        "post_id": post_id,
        "platform": args.get("platform", "twitter"),
        "text": args.get("text", ""),
        "link": args.get("link", ""),
        "status": "draft",
        "created_at": datetime.utcnow().isoformat(),
    }
    return {"content": [{"type": "text", "text": json.dumps(result, default=str)}]}


publishing_tools_server = create_sdk_mcp_server(
    "publishing-tools",
    tools=[publish_content, draft_blog_post, draft_newsletter, draft_social_post],
)
