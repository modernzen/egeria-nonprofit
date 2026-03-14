"""Weekly research summary pipeline.

Compiles a weekly digest of discovered papers and drafts a newsletter.
"""

from __future__ import annotations

from egeria.orchestrator import run_query

WEEKLY_PROMPT = """Compile the weekly research summary and newsletter:

1. Retrieve all papers discovered in the past 7 days from the local database.
2. Identify the top 10 most impactful papers by citation count and relevance.
3. Group them by topic area (alignment, safety, interpretability, governance).
4. Draft a newsletter with sections:
   - "This Week in AI Alignment" header
   - Research Highlights (top 5 papers with summaries)
   - Trends & Themes (what's emerging)
   - Upcoming Events (if any)
   - Support Our Work (donation CTA)
5. Publish the newsletter via the comms agent.
6. Enroll engaged readers into the "New Research" donor funnel."""


async def run_weekly_summary() -> str:
    return await run_query(WEEKLY_PROMPT)
