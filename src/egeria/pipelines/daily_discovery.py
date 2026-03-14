"""Daily research discovery pipeline.

Searches arXiv, Semantic Scholar, and OpenAlex for new AI alignment papers,
deduplicates, ranks by relevance, and stores in SQLite.
"""

from __future__ import annotations

from egeria.orchestrator import run_query

DAILY_PROMPT = """Run the daily research discovery pipeline:

1. Search arXiv for recent papers on: "AI alignment", "AI safety", "RLHF", "constitutional AI", "mechanistic interpretability"
2. Search Semantic Scholar for: "AI alignment", "value alignment", "reward hacking"
3. Search OpenAlex for: "artificial intelligence safety", "AI governance"
4. Summarize the top 5 most relevant new papers found across all sources.
5. Note any emerging trends or recurring themes.

Focus on papers from the last 7 days. Deduplicate across sources."""


async def run_daily_discovery() -> str:
    return await run_query(DAILY_PROMPT)
