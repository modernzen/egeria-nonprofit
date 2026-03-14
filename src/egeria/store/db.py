"""SQLite database wrapper."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from egeria.models.paper import Paper
from egeria.models.policy_brief import PolicyBrief
from egeria.models.donation import Donation
from egeria.models.event import Event

MIGRATIONS_DIR = Path(__file__).parent / "migrations"


class Database:
    """Thin wrapper around SQLite for Egeria data."""

    def __init__(self, db_path: str | Path = "./egeria.db") -> None:
        self.db_path = str(db_path)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self._run_migrations()

    def _run_migrations(self) -> None:
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS _migrations (name TEXT PRIMARY KEY, applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)"
        )
        applied = {
            row["name"]
            for row in self.conn.execute("SELECT name FROM _migrations").fetchall()
        }
        migration_files = sorted(MIGRATIONS_DIR.glob("*.sql"))
        for mf in migration_files:
            if mf.name not in applied:
                self.conn.executescript(mf.read_text())
                self.conn.execute(
                    "INSERT INTO _migrations (name) VALUES (?)", (mf.name,)
                )
                self.conn.commit()

    # ── Papers ──────────────────────────────────────────────

    def upsert_paper(self, paper: Paper) -> None:
        self.conn.execute(
            """INSERT INTO papers (id, title, authors, abstract, url, source, external_id,
               published_date, categories, citation_count, relevance_score, summary, discovered_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(id) DO UPDATE SET
                 title=excluded.title, authors=excluded.authors, abstract=excluded.abstract,
                 url=excluded.url, citation_count=excluded.citation_count,
                 relevance_score=excluded.relevance_score, summary=excluded.summary""",
            (
                paper.id,
                paper.title,
                json.dumps(paper.authors),
                paper.abstract,
                paper.url,
                paper.source,
                paper.external_id,
                paper.published_date.isoformat() if paper.published_date else None,
                json.dumps(paper.categories),
                paper.citation_count,
                paper.relevance_score,
                paper.summary,
                paper.discovered_at.isoformat(),
            ),
        )
        self.conn.commit()

    def get_papers(self, limit: int = 50, source: str | None = None) -> list[Paper]:
        query = "SELECT * FROM papers"
        params: list = []
        if source:
            query += " WHERE source = ?"
            params.append(source)
        query += " ORDER BY discovered_at DESC LIMIT ?"
        params.append(limit)
        rows = self.conn.execute(query, params).fetchall()
        return [self._row_to_paper(r) for r in rows]

    def get_paper(self, paper_id: str) -> Paper | None:
        row = self.conn.execute("SELECT * FROM papers WHERE id = ?", (paper_id,)).fetchone()
        return self._row_to_paper(row) if row else None

    def _row_to_paper(self, row: sqlite3.Row) -> Paper:
        return Paper(
            id=row["id"],
            title=row["title"],
            authors=json.loads(row["authors"]),
            abstract=row["abstract"],
            url=row["url"],
            source=row["source"],
            external_id=row["external_id"],
            published_date=row["published_date"],
            categories=json.loads(row["categories"]),
            citation_count=row["citation_count"],
            relevance_score=row["relevance_score"],
            summary=row["summary"],
            discovered_at=row["discovered_at"],
        )

    # ── Policy Briefs ──────────────────────────────────────

    def upsert_policy_brief(self, brief: PolicyBrief) -> None:
        self.conn.execute(
            """INSERT INTO policy_briefs (id, title, summary, body, source_paper_ids,
               status, reviewer_notes, created_at, reviewed_at, published_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(id) DO UPDATE SET
                 title=excluded.title, summary=excluded.summary, body=excluded.body,
                 source_paper_ids=excluded.source_paper_ids, status=excluded.status,
                 reviewer_notes=excluded.reviewer_notes, reviewed_at=excluded.reviewed_at,
                 published_at=excluded.published_at""",
            (
                brief.id,
                brief.title,
                brief.summary,
                brief.body,
                json.dumps(brief.source_paper_ids),
                brief.status.value,
                brief.reviewer_notes,
                brief.created_at.isoformat(),
                brief.reviewed_at.isoformat() if brief.reviewed_at else None,
                brief.published_at.isoformat() if brief.published_at else None,
            ),
        )
        self.conn.commit()

    def get_policy_brief(self, brief_id: str) -> PolicyBrief | None:
        row = self.conn.execute(
            "SELECT * FROM policy_briefs WHERE id = ?", (brief_id,)
        ).fetchone()
        if not row:
            return None
        return PolicyBrief(
            id=row["id"],
            title=row["title"],
            summary=row["summary"],
            body=row["body"],
            source_paper_ids=json.loads(row["source_paper_ids"]),
            status=row["status"],
            reviewer_notes=row["reviewer_notes"],
            created_at=row["created_at"],
            reviewed_at=row["reviewed_at"],
            published_at=row["published_at"],
        )

    def list_policy_briefs(self, status: str | None = None, limit: int = 50) -> list[PolicyBrief]:
        query = "SELECT * FROM policy_briefs"
        params: list = []
        if status:
            query += " WHERE status = ?"
            params.append(status)
        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)
        rows = self.conn.execute(query, params).fetchall()
        return [
            PolicyBrief(
                id=r["id"], title=r["title"], summary=r["summary"], body=r["body"],
                source_paper_ids=json.loads(r["source_paper_ids"]),
                status=r["status"], reviewer_notes=r["reviewer_notes"],
                created_at=r["created_at"], reviewed_at=r["reviewed_at"],
                published_at=r["published_at"],
            )
            for r in rows
        ]

    # ── Donations ──────────────────────────────────────────

    def insert_donation(self, donation: Donation) -> None:
        self.conn.execute(
            """INSERT INTO donations (id, stripe_payment_link_id, stripe_session_id,
               amount_cents, currency, donor_email, donor_name, donation_type, campaign, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                donation.id,
                donation.stripe_payment_link_id,
                donation.stripe_session_id,
                donation.amount_cents,
                donation.currency,
                donation.donor_email,
                donation.donor_name,
                donation.donation_type.value,
                donation.campaign,
                donation.created_at.isoformat(),
            ),
        )
        self.conn.commit()

    def list_donations(self, campaign: str | None = None, limit: int = 50) -> list[Donation]:
        query = "SELECT * FROM donations"
        params: list = []
        if campaign:
            query += " WHERE campaign = ?"
            params.append(campaign)
        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)
        rows = self.conn.execute(query, params).fetchall()
        return [
            Donation(
                id=r["id"], stripe_payment_link_id=r["stripe_payment_link_id"],
                stripe_session_id=r["stripe_session_id"], amount_cents=r["amount_cents"],
                currency=r["currency"], donor_email=r["donor_email"],
                donor_name=r["donor_name"], donation_type=r["donation_type"],
                campaign=r["campaign"], created_at=r["created_at"],
            )
            for r in rows
        ]

    # ── Events ─────────────────────────────────────────────

    def upsert_event(self, event: Event) -> None:
        self.conn.execute(
            """INSERT INTO events (id, luma_event_id, title, description, start_time,
               end_time, location, url, cover_image_url, capacity, rsvp_count,
               donation_link, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(id) DO UPDATE SET
                 title=excluded.title, description=excluded.description,
                 start_time=excluded.start_time, end_time=excluded.end_time,
                 location=excluded.location, url=excluded.url,
                 cover_image_url=excluded.cover_image_url, capacity=excluded.capacity,
                 rsvp_count=excluded.rsvp_count, donation_link=excluded.donation_link""",
            (
                event.id,
                event.luma_event_id,
                event.title,
                event.description,
                event.start_time.isoformat() if event.start_time else None,
                event.end_time.isoformat() if event.end_time else None,
                event.location,
                event.url,
                event.cover_image_url,
                event.capacity,
                event.rsvp_count,
                event.donation_link,
                event.created_at.isoformat(),
            ),
        )
        self.conn.commit()

    def get_event(self, event_id: str) -> Event | None:
        row = self.conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
        if not row:
            return None
        return Event(
            id=row["id"], luma_event_id=row["luma_event_id"], title=row["title"],
            description=row["description"], start_time=row["start_time"],
            end_time=row["end_time"], location=row["location"], url=row["url"],
            cover_image_url=row["cover_image_url"], capacity=row["capacity"],
            rsvp_count=row["rsvp_count"], donation_link=row["donation_link"],
            created_at=row["created_at"],
        )

    def list_events(self, limit: int = 50) -> list[Event]:
        rows = self.conn.execute(
            "SELECT * FROM events ORDER BY start_time DESC LIMIT ?", (limit,)
        ).fetchall()
        return [
            Event(
                id=r["id"], luma_event_id=r["luma_event_id"], title=r["title"],
                description=r["description"], start_time=r["start_time"],
                end_time=r["end_time"], location=r["location"], url=r["url"],
                cover_image_url=r["cover_image_url"], capacity=r["capacity"],
                rsvp_count=r["rsvp_count"], donation_link=r["donation_link"],
                created_at=r["created_at"],
            )
            for r in rows
        ]

    # ── Contacts & Funnels ─────────────────────────────────

    def upsert_contact(self, email: str, name: str = "", source: str = "") -> None:
        self.conn.execute(
            """INSERT INTO contacts (email, name, source) VALUES (?, ?, ?)
               ON CONFLICT(email) DO UPDATE SET name=excluded.name""",
            (email, name, source),
        )
        self.conn.commit()

    def get_contact(self, email: str) -> dict | None:
        row = self.conn.execute("SELECT * FROM contacts WHERE email = ?", (email,)).fetchone()
        return dict(row) if row else None

    def create_funnel(self, funnel_id: str, name: str, trigger: str, steps: list[dict], donation_ask: str = "") -> None:
        self.conn.execute(
            "INSERT INTO funnels (id, name, trigger, steps, donation_ask) VALUES (?, ?, ?, ?, ?)",
            (funnel_id, name, trigger, json.dumps(steps), donation_ask),
        )
        self.conn.commit()

    def list_funnels(self) -> list[dict]:
        rows = self.conn.execute("SELECT * FROM funnels ORDER BY created_at DESC").fetchall()
        return [dict(r) | {"steps": json.loads(r["steps"])} for r in rows]

    def get_funnel(self, funnel_id: str) -> dict | None:
        row = self.conn.execute("SELECT * FROM funnels WHERE id = ?", (funnel_id,)).fetchone()
        if not row:
            return None
        return dict(row) | {"steps": json.loads(row["steps"])}

    def add_contact_to_funnel(self, email: str, funnel_id: str) -> None:
        self.conn.execute(
            "INSERT OR IGNORE INTO funnel_enrollments (contact_email, funnel_id, current_step) VALUES (?, ?, 0)",
            (email, funnel_id),
        )
        self.conn.commit()

    def advance_funnel_step(self, email: str, funnel_id: str) -> int:
        self.conn.execute(
            "UPDATE funnel_enrollments SET current_step = current_step + 1 WHERE contact_email = ? AND funnel_id = ?",
            (email, funnel_id),
        )
        self.conn.commit()
        row = self.conn.execute(
            "SELECT current_step FROM funnel_enrollments WHERE contact_email = ? AND funnel_id = ?",
            (email, funnel_id),
        ).fetchone()
        return row["current_step"] if row else -1

    def get_funnel_enrollments(self, funnel_id: str) -> list[dict]:
        rows = self.conn.execute(
            "SELECT * FROM funnel_enrollments WHERE funnel_id = ?", (funnel_id,)
        ).fetchall()
        return [dict(r) for r in rows]

    # ── Email Log ──────────────────────────────────────────

    def log_email(self, to: str, subject: str, campaign: str = "", funnel_id: str = "") -> None:
        self.conn.execute(
            "INSERT INTO email_log (recipient, subject, campaign, funnel_id) VALUES (?, ?, ?, ?)",
            (to, subject, campaign, funnel_id),
        )
        self.conn.commit()

    def list_email_log(self, recipient: str | None = None, campaign: str | None = None, limit: int = 100) -> list[dict]:
        query = "SELECT * FROM email_log WHERE 1=1"
        params: list = []
        if recipient:
            query += " AND recipient = ?"
            params.append(recipient)
        if campaign:
            query += " AND campaign = ?"
            params.append(campaign)
        query += " ORDER BY sent_at DESC LIMIT ?"
        params.append(limit)
        return [dict(r) for r in self.conn.execute(query, params).fetchall()]

    def close(self) -> None:
        self.conn.close()
