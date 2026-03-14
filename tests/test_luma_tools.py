"""Tests for Lu.ma event tools — using mocked HTTP responses."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch, AsyncMock

import pytest

from egeria.tools.luma_tools import create_luma_event, get_luma_event


@pytest.mark.asyncio
async def test_create_luma_event(tmp_path: Path):
    """Test creating a Lu.ma event stores it locally."""
    mock_response = AsyncMock()
    mock_response.json.return_value = {
        "event": {
            "api_id": "evt_abc123",
            "url": "https://lu.ma/test-event",
        }
    }
    mock_response.raise_for_status = lambda: None

    mock_client = AsyncMock()
    mock_client.post.return_value = mock_response
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with patch("egeria.tools.luma_tools.httpx.AsyncClient", return_value=mock_client), \
         patch("egeria.tools.luma_tools.config") as mock_config:
        mock_config.luma_api_key = "test_key"
        mock_config.db_path = tmp_path / "test.db"

        result = await create_luma_event({
            "name": "AI Alignment Workshop",
            "description": "A workshop on alignment techniques",
            "start_at": "2026-04-01T10:00:00Z",
            "end_at": "2026-04-01T11:00:00Z",
            "location": "Virtual",
        })

    event_data = json.loads(result["content"][0]["text"])
    assert event_data["title"] == "AI Alignment Workshop"
    assert event_data["luma_event_id"] == "evt_abc123"


@pytest.mark.asyncio
async def test_get_luma_event():
    """Test retrieving a Lu.ma event."""
    mock_response = AsyncMock()
    mock_response.json.return_value = {
        "event": {"api_id": "evt_abc123", "name": "Test Event"}
    }
    mock_response.raise_for_status = lambda: None

    mock_client = AsyncMock()
    mock_client.get.return_value = mock_response
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with patch("egeria.tools.luma_tools.httpx.AsyncClient", return_value=mock_client), \
         patch("egeria.tools.luma_tools.config") as mock_config:
        mock_config.luma_api_key = "test_key"

        result = await get_luma_event({"event_id": "evt_abc123"})

    data = json.loads(result["content"][0]["text"])
    assert data["event"]["api_id"] == "evt_abc123"
