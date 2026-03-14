# Egeria Nonprofit

Agentic nonprofit platform for AI alignment research. Built with the Anthropic Agent SDK (Python).

## Architecture

Multi-agent system with an Opus orchestrator routing to five specialized sub-agents:
- **Research** (Sonnet): paper discovery via arXiv, Semantic Scholar, OpenAlex
- **Policy** (Opus): drafts policy briefs — requires human review before publishing
- **Fundraising** (Sonnet): Stripe donation links, donor funnels, email outreach
- **Events** (Sonnet): Lu.ma event management
- **Communications** (Sonnet): blog posts, newsletters, social media

## Key Conventions

- All tools are implemented as in-process SDK MCP servers (`create_sdk_mcp_server`)
- Stripe uses the official MCP server via `.mcp.json`
- Policy publishing has a human review gate enforced via `PreToolUse` hook
- Research and comms publish autonomously (no review gate)
- Donations flow through Granite City Foundation (fiscal sponsor)
- SQLite for local state (papers, events, donations, funnels, contacts)

## Running

```bash
pip install -e ".[dev]"
egeria                    # interactive CLI
egeria "Find papers on RLHF"  # single query
```

## Testing

```bash
pytest
```
