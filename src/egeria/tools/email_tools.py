"""Email sending tools MCP server — SMTP or API-based."""

from __future__ import annotations

import json
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from claude_agent_sdk import tool, create_sdk_mcp_server

from egeria.config import config
from egeria.store.db import Database


def _get_db() -> Database:
    return Database(config.db_path)


def _send_smtp(to: str, subject: str, body_html: str, body_text: str = "") -> None:
    """Send an email via SMTP."""
    msg = MIMEMultipart("alternative")
    msg["From"] = config.email_address
    msg["To"] = to
    msg["Subject"] = subject
    msg["Reply-To"] = config.email_address

    if body_text:
        msg.attach(MIMEText(body_text, "plain"))
    msg.attach(MIMEText(body_html, "html"))

    with smtplib.SMTP(config.email_smtp_host, config.email_smtp_port) as server:
        server.starttls()
        server.login(config.email_address, config.email_password)
        server.send_message(msg)


@tool(
    "send_email",
    "Send a single email to a recipient.",
    {
        "to": str,
        "subject": str,
        "body_html": str,
        "body_text": str,
        "campaign": str,
    },
)
async def send_email(args: dict) -> dict:
    to = args["to"]
    subject = args["subject"]
    body_html = args["body_html"]
    body_text = args.get("body_text", "")
    campaign = args.get("campaign", "")

    _send_smtp(to, subject, body_html, body_text)

    db = _get_db()
    try:
        db.log_email(to=to, subject=subject, campaign=campaign)
    finally:
        db.close()

    return {"content": [{"type": "text", "text": f"Email sent to {to}: {subject}"}]}


@tool(
    "send_bulk_email",
    "Send personalized emails to a list of recipients using a template.",
    {
        "recipients": list,
        "subject_template": str,
        "body_html_template": str,
        "campaign": str,
    },
)
async def send_bulk_email(args: dict) -> dict:
    recipients = args["recipients"]  # list of {"email": str, "name": str, ...}
    subject_template = args["subject_template"]
    body_html_template = args["body_html_template"]
    campaign = args.get("campaign", "")

    sent = 0
    errors = []
    db = _get_db()
    try:
        for r in recipients:
            email = r.get("email", "")
            name = r.get("name", "")
            subject = subject_template.replace("{{name}}", name)
            body = body_html_template.replace("{{name}}", name)
            for key, val in r.items():
                subject = subject.replace(f"{{{{{key}}}}}", str(val))
                body = body.replace(f"{{{{{key}}}}}", str(val))
            try:
                _send_smtp(email, subject, body)
                db.log_email(to=email, subject=subject, campaign=campaign)
                sent += 1
            except Exception as e:
                errors.append({"email": email, "error": str(e)})
    finally:
        db.close()

    return {
        "content": [
            {
                "type": "text",
                "text": json.dumps({"sent": sent, "errors": errors}),
            }
        ]
    }


@tool(
    "list_email_history",
    "Query sent emails by recipient, campaign, or date range.",
    {
        "recipient": str,
        "campaign": str,
        "limit": int,
    },
)
async def list_email_history(args: dict) -> dict:
    db = _get_db()
    try:
        logs = db.list_email_log(
            recipient=args.get("recipient"),
            campaign=args.get("campaign"),
            limit=args.get("limit", 100),
        )
    finally:
        db.close()

    return {"content": [{"type": "text", "text": json.dumps(logs, default=str)}]}


email_tools_server = create_sdk_mcp_server(
    "email-tools",
    tools=[send_email, send_bulk_email, list_email_history],
)
