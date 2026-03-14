"""Tests for pipeline prompt construction."""

from __future__ import annotations

from egeria.pipelines.daily_discovery import DAILY_PROMPT
from egeria.pipelines.weekly_summary import WEEKLY_PROMPT


def test_daily_discovery_prompt_covers_key_topics():
    assert "arXiv" in DAILY_PROMPT
    assert "Semantic Scholar" in DAILY_PROMPT
    assert "OpenAlex" in DAILY_PROMPT
    assert "RLHF" in DAILY_PROMPT
    assert "alignment" in DAILY_PROMPT.lower()


def test_weekly_summary_prompt_covers_newsletter():
    assert "newsletter" in WEEKLY_PROMPT.lower()
    assert "Research Highlights" in WEEKLY_PROMPT
    assert "donor funnel" in WEEKLY_PROMPT.lower()
