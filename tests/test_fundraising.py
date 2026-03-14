"""Tests for fundraising tools — funnels, contacts, email logging."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest

from egeria.store.db import Database
from egeria.tools.funnel_tools import (
    create_funnel,
    list_funnels,
    add_contact_to_funnel,
    advance_funnel_step,
    get_funnel_metrics,
)


@pytest.mark.asyncio
async def test_create_funnel(tmp_path: Path):
    with patch("egeria.tools.funnel_tools.config") as mock_config:
        mock_config.db_path = tmp_path / "test.db"

        result = await create_funnel({
            "name": "Post-Event Funnel",
            "trigger": "event_attendance",
            "steps": [
                {"label": "Thank You Email"},
                {"label": "Impact Report"},
                {"label": "Recurring Donation Ask"},
            ],
            "donation_ask": "Support AI alignment research",
        })

    data = json.loads(result["content"][0]["text"])
    assert data["name"] == "Post-Event Funnel"
    assert data["trigger"] == "event_attendance"
    assert len(data["steps"]) == 3


@pytest.mark.asyncio
async def test_add_contact_and_advance(tmp_path: Path):
    db_path = tmp_path / "test.db"

    with patch("egeria.tools.funnel_tools.config") as mock_config:
        mock_config.db_path = db_path

        # Create funnel
        result = await create_funnel({
            "name": "Test Funnel",
            "trigger": "manual",
            "steps": [{"label": "Step 1"}, {"label": "Step 2"}],
        })
        funnel_data = json.loads(result["content"][0]["text"])
        funnel_id = funnel_data["id"]

        # Add contact
        result = await add_contact_to_funnel({
            "email": "test@example.com",
            "name": "Test User",
            "funnel_id": funnel_id,
        })
        assert "enrolled" in result["content"][0]["text"]

        # Advance step
        result = await advance_funnel_step({
            "email": "test@example.com",
            "funnel_id": funnel_id,
        })
        assert "step 1" in result["content"][0]["text"]


@pytest.mark.asyncio
async def test_funnel_metrics(tmp_path: Path):
    db_path = tmp_path / "test.db"

    with patch("egeria.tools.funnel_tools.config") as mock_config:
        mock_config.db_path = db_path

        result = await create_funnel({
            "name": "Metrics Test",
            "trigger": "manual",
            "steps": [{"label": "Awareness"}, {"label": "Conversion"}],
        })
        funnel_id = json.loads(result["content"][0]["text"])["id"]

        await add_contact_to_funnel({
            "email": "a@test.com", "name": "A", "funnel_id": funnel_id,
        })
        await add_contact_to_funnel({
            "email": "b@test.com", "name": "B", "funnel_id": funnel_id,
        })

        result = await get_funnel_metrics({"funnel_id": funnel_id})
        metrics = json.loads(result["content"][0]["text"])
        assert metrics["total_enrolled"] == 2
        assert metrics["funnel_name"] == "Metrics Test"
