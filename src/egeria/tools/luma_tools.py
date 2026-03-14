"""Lu.ma event management tools MCP server."""

from __future__ import annotations

import json
import uuid

import httpx

from claude_agent_sdk import tool, create_sdk_mcp_server

from egeria.config import config
from egeria.models.event import Event
from egeria.store.db import Database

LUMA_API_BASE = "https://api.lu.ma/public/v1"


def _get_db() -> Database:
    return Database(config.db_path)


def _luma_headers() -> dict[str, str]:
    return {
        "Authorization": f"Bearer {config.luma_api_key}",
        "Content-Type": "application/json",
        "accept": "application/json",
    }


@tool(
    "create_luma_event",
    "Create a new event on Lu.ma.",
    {
        "name": str,
        "description": str,
        "start_at": str,
        "end_at": str,
        "location": str,
        "cover_image_url": str,
        "capacity": int,
    },
)
async def create_luma_event(args: dict) -> dict:
    payload = {
        "name": args["name"],
        "description": args.get("description", ""),
        "start_at": args["start_at"],
        "end_at": args.get("end_at", ""),
        "geo_address_json": {"city": args.get("location", "Virtual")},
    }
    if args.get("cover_image_url"):
        payload["cover_url"] = args["cover_image_url"]

    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{LUMA_API_BASE}/event/create",
            headers=_luma_headers(),
            json=payload,
        )
        resp.raise_for_status()
        data = resp.json()

    event_data = data.get("event", data)
    event = Event(
        id=f"luma:{event_data.get('api_id', uuid.uuid4().hex)}",
        luma_event_id=event_data.get("api_id", ""),
        title=args["name"],
        description=args.get("description", ""),
        start_time=args["start_at"],
        end_time=args.get("end_at"),
        location=args.get("location", "Virtual"),
        url=event_data.get("url", ""),
        cover_image_url=args.get("cover_image_url", ""),
        capacity=args.get("capacity"),
    )
    db = _get_db()
    try:
        db.upsert_event(event)
    finally:
        db.close()

    return {"content": [{"type": "text", "text": json.dumps(event.model_dump(mode="json"), default=str)}]}


@tool(
    "get_luma_event",
    "Get details of a Lu.ma event by its API ID.",
    {"event_id": str},
)
async def get_luma_event(args: dict) -> dict:
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{LUMA_API_BASE}/event/get",
            headers=_luma_headers(),
            params={"api_id": args["event_id"]},
        )
        resp.raise_for_status()
        data = resp.json()

    return {"content": [{"type": "text", "text": json.dumps(data, default=str)}]}


@tool(
    "list_luma_events",
    "List upcoming events from the Lu.ma calendar.",
    {"limit": int},
)
async def list_luma_events(args: dict) -> dict:
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{LUMA_API_BASE}/event/list",
            headers=_luma_headers(),
        )
        resp.raise_for_status()
        data = resp.json()

    entries = data.get("entries", data.get("events", []))
    limit = args.get("limit", 20)
    return {"content": [{"type": "text", "text": json.dumps(entries[:limit], default=str)}]}


@tool(
    "update_luma_event",
    "Update fields on an existing Lu.ma event.",
    {"event_id": str, "updates": dict},
)
async def update_luma_event(args: dict) -> dict:
    payload = {"api_id": args["event_id"], **args.get("updates", {})}
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{LUMA_API_BASE}/event/update",
            headers=_luma_headers(),
            json=payload,
        )
        resp.raise_for_status()
        data = resp.json()

    return {"content": [{"type": "text", "text": json.dumps(data, default=str)}]}


@tool(
    "delete_luma_event",
    "Delete a Lu.ma event by its API ID.",
    {"event_id": str},
)
async def delete_luma_event(args: dict) -> dict:
    async with httpx.AsyncClient() as client:
        resp = await client.delete(
            f"{LUMA_API_BASE}/event/delete",
            headers=_luma_headers(),
            params={"api_id": args["event_id"]},
        )
        resp.raise_for_status()

    return {"content": [{"type": "text", "text": f"Event {args['event_id']} deleted."}]}


@tool(
    "get_luma_event_guests",
    "Get the guest list (RSVPs) for a Lu.ma event.",
    {"event_id": str},
)
async def get_luma_event_guests(args: dict) -> dict:
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{LUMA_API_BASE}/event/get-guests",
            headers=_luma_headers(),
            params={"event_api_id": args["event_id"]},
        )
        resp.raise_for_status()
        data = resp.json()

    return {"content": [{"type": "text", "text": json.dumps(data, default=str)}]}


@tool(
    "invite_to_luma_event",
    "Send an invitation to an email address for a Lu.ma event.",
    {"event_id": str, "email": str},
)
async def invite_to_luma_event(args: dict) -> dict:
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{LUMA_API_BASE}/event/invite",
            headers=_luma_headers(),
            json={"event_api_id": args["event_id"], "email": args["email"]},
        )
        resp.raise_for_status()
        data = resp.json()

    return {"content": [{"type": "text", "text": json.dumps(data, default=str)}]}


@tool(
    "create_luma_event_with_donation",
    "Create a Lu.ma event and attach a Stripe donation link (stored locally).",
    {"name": str, "description": str, "start_at": str, "end_at": str, "location": str, "donation_link": str},
)
async def create_luma_event_with_donation(args: dict) -> dict:
    # First create the event
    create_args = {k: v for k, v in args.items() if k != "donation_link"}
    result = await create_luma_event(create_args)

    # Update local DB with donation link
    event_text = result["content"][0]["text"]
    event_data = json.loads(event_text)
    db = _get_db()
    try:
        event = db.get_event(event_data.get("id", ""))
        if event:
            event.donation_link = args.get("donation_link", "")
            db.upsert_event(event)
            event_data["donation_link"] = event.donation_link
    finally:
        db.close()

    return {"content": [{"type": "text", "text": json.dumps(event_data, default=str)}]}


luma_tools_server = create_sdk_mcp_server(
    "luma-tools",
    tools=[
        create_luma_event,
        get_luma_event,
        list_luma_events,
        update_luma_event,
        delete_luma_event,
        get_luma_event_guests,
        invite_to_luma_event,
        create_luma_event_with_donation,
    ],
)
