"""Tests for the orchestrator wiring."""

from __future__ import annotations

from egeria.orchestrator import build_options, SYSTEM_PROMPT


def test_build_options_has_all_agents():
    options = build_options()
    assert "research" in options.agents
    assert "policy" in options.agents
    assert "fundraising" in options.agents
    assert "events" in options.agents
    assert "comms" in options.agents


def test_build_options_has_mcp_servers():
    options = build_options()
    assert "research" in options.mcp_servers
    assert "luma" in options.mcp_servers
    assert "email" in options.mcp_servers
    assert "funnels" in options.mcp_servers
    assert "publishing" in options.mcp_servers
    assert "review" in options.mcp_servers
    assert "stripe" in options.mcp_servers


def test_build_options_has_hooks():
    options = build_options()
    assert "PreToolUse" in options.hooks
    assert "PostToolUse" in options.hooks
    assert len(options.hooks["PreToolUse"]) == 2  # audit + review gate
    assert len(options.hooks["PostToolUse"]) == 1  # audit


def test_system_prompt_mentions_all_agents():
    assert "research" in SYSTEM_PROMPT.lower()
    assert "policy" in SYSTEM_PROMPT.lower()
    assert "fundraising" in SYSTEM_PROMPT.lower()
    assert "events" in SYSTEM_PROMPT.lower()
    assert "comms" in SYSTEM_PROMPT.lower()


def test_least_privilege_tools():
    """Verify agents only get tools they need."""
    options = build_options()

    research_tools = options.agents["research"].tools
    assert "search_arxiv" in research_tools
    assert "send_email" not in research_tools
    assert "create_luma_event" not in research_tools

    fundraising_tools = options.agents["fundraising"].tools
    assert "send_email" in fundraising_tools
    assert "create_funnel" in fundraising_tools
    assert "search_arxiv" not in fundraising_tools

    events_tools = options.agents["events"].tools
    assert "create_luma_event" in events_tools
    assert "search_arxiv" not in events_tools
    assert "send_email" not in events_tools

    policy_tools = options.agents["policy"].tools
    assert "submit_for_review" in policy_tools
    assert "publish_content" not in policy_tools
