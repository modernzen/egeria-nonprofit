"""Tests for research tools — using mocked API responses."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

from egeria.store.db import Database
from egeria.tools.research_tools import search_arxiv, get_stored_papers


@pytest.fixture
def mock_db(tmp_path: Path):
    db = Database(tmp_path / "test.db")
    yield db
    db.close()


@pytest.mark.asyncio
async def test_search_arxiv_stores_papers(tmp_path: Path):
    """Test that arXiv search stores results in the database."""
    mock_result = MagicMock()
    mock_result.entry_id = "http://arxiv.org/abs/2401.12345"
    mock_result.title = "AI Alignment via RLHF"
    mock_result.authors = [MagicMock(name="Author One")]
    mock_result.summary = "This paper explores alignment techniques..."
    mock_result.published = None
    mock_result.categories = ["cs.AI"]

    mock_client = MagicMock()
    mock_client.results.return_value = [mock_result]

    with patch("egeria.tools.research_tools.arxiv.Client", return_value=mock_client), \
         patch("egeria.tools.research_tools.config") as mock_config:
        mock_config.db_path = tmp_path / "test.db"

        result = await search_arxiv({"query": "RLHF alignment", "max_results": 5})

    content = json.loads(result["content"][0]["text"])
    assert content["count"] == 1
    assert content["papers"][0]["title"] == "AI Alignment via RLHF"
    assert content["papers"][0]["source"] == "arxiv"


@pytest.mark.asyncio
async def test_get_stored_papers_returns_from_db(tmp_path: Path):
    """Test that get_stored_papers reads from the local database."""
    from egeria.models.paper import Paper

    db = Database(tmp_path / "test.db")
    paper = Paper(
        id="arxiv:1234",
        title="Test Paper",
        authors=["Author"],
        abstract="Abstract",
        url="http://example.com",
        source="arxiv",
        external_id="1234",
    )
    db.upsert_paper(paper)
    db.close()

    with patch("egeria.tools.research_tools.config") as mock_config:
        mock_config.db_path = tmp_path / "test.db"

        result = await get_stored_papers({"limit": 10})

    content = json.loads(result["content"][0]["text"])
    assert content["count"] == 1
    assert content["papers"][0]["id"] == "arxiv:1234"
