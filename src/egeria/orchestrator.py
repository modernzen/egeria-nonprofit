"""Orchestrator — top-level agent wiring for the Egeria multi-agent system.

Routes user requests to specialized sub-agents via an Opus orchestrator.
Each agent gets least-privilege tool access through dedicated MCP servers.
"""

from __future__ import annotations

from claude_agent_sdk import (
    ClaudeSDKClient,
    ClaudeAgentOptions,
    AgentDefinition,
    HookMatcher,
    AssistantMessage,
    ResultMessage,
    TextBlock,
)

from egeria.agents.research import research_agent
from egeria.agents.policy import policy_agent
from egeria.agents.fundraising import fundraising_agent
from egeria.agents.events import events_agent
from egeria.agents.comms import comms_agent
from egeria.tools.research_tools import research_tools_server
from egeria.tools.luma_tools import luma_tools_server
from egeria.tools.email_tools import email_tools_server
from egeria.tools.funnel_tools import funnel_tools_server
from egeria.tools.publishing_tools import publishing_tools_server
from egeria.tools.review_tools import review_tools_server
from egeria.hooks.audit import audit_pre_tool, audit_post_tool
from egeria.hooks.review_gate import review_gate_hook
from egeria.hooks.observatory import observatory_hook

SYSTEM_PROMPT = """You are the Egeria Nonprofit orchestrator, an AI system that coordinates specialized agents for an AI alignment research nonprofit.

You have access to the following sub-agents — delegate tasks to the appropriate agent:

1. **research** — Discovers papers on AI alignment, safety, and interpretability from arXiv, Semantic Scholar, and OpenAlex. Use for any research-related queries.

2. **policy** — Drafts policy briefs and recommendations from research findings. Policy content ALWAYS requires human review before publication.

3. **fundraising** — Creates Stripe donation links, manages donor capture funnels, and sends outreach emails. Donations flow through Granite City Foundation (fiscal sponsor).

4. **events** — Creates and manages events on Lu.ma, handles RSVPs and invitations.

5. **comms** — Writes blog posts, newsletters, and social media content. Publishes research and general content autonomously.

Routing guidelines:
- "Find papers on X" → research agent
- "Draft a policy brief on X" → policy agent (will require review)
- "Create a donation link" → fundraising agent
- "Create an event" → events agent
- "Write a blog post / newsletter" → comms agent
- Cross-domain requests (e.g., "create an event with a donation link") → coordinate between agents

Always be transparent about which agent is handling the request."""


def build_options(
    system_prompt: str = SYSTEM_PROMPT,
    max_turns: int = 50,
) -> ClaudeAgentOptions:
    """Build the ClaudeAgentOptions for the Egeria orchestrator."""
    return ClaudeAgentOptions(
        model="claude-opus-4-6",
        system_prompt=system_prompt,
        permission_mode="acceptEdits",
        max_turns=max_turns,
        allowed_tools=["Agent"],
        # MCP servers — each provides tools for specific agents
        mcp_servers={
            "research": research_tools_server,
            "luma": luma_tools_server,
            "email": email_tools_server,
            "funnels": funnel_tools_server,
            "publishing": publishing_tools_server,
            "review": review_tools_server,
            "stripe": {"command": "npx", "args": ["@stripe/mcp@latest"]},
        },
        # Sub-agent definitions with least-privilege tool access
        agents={
            "research": AgentDefinition(
                description=research_agent.description,
                prompt=research_agent.prompt,
                tools=["search_arxiv", "search_semantic_scholar", "search_openalex", "get_stored_papers"],
            ),
            "policy": AgentDefinition(
                description=policy_agent.description,
                prompt=policy_agent.prompt,
                tools=[
                    "search_arxiv", "search_semantic_scholar", "search_openalex", "get_stored_papers",
                    "submit_for_review", "check_review_status", "list_pending_reviews",
                ],
            ),
            "fundraising": AgentDefinition(
                description=fundraising_agent.description,
                prompt=fundraising_agent.prompt,
                tools=[
                    "send_email", "send_bulk_email", "list_email_history",
                    "create_funnel", "list_funnels", "get_funnel_metrics",
                    "add_contact_to_funnel", "advance_funnel_step",
                    # Stripe tools come from the Stripe MCP server
                ],
            ),
            "events": AgentDefinition(
                description=events_agent.description,
                prompt=events_agent.prompt,
                tools=[
                    "create_luma_event", "get_luma_event", "list_luma_events",
                    "update_luma_event", "delete_luma_event",
                    "get_luma_event_guests", "invite_to_luma_event",
                    "create_luma_event_with_donation",
                ],
            ),
            "comms": AgentDefinition(
                description=comms_agent.description,
                prompt=comms_agent.prompt,
                tools=[
                    "publish_content", "draft_blog_post", "draft_newsletter", "draft_social_post",
                    "send_email", "send_bulk_email",
                ],
            ),
        },
        # Hooks
        hooks={
            "PreToolUse": [
                # Audit all tool calls
                HookMatcher(matcher=".*", hooks=[audit_pre_tool]),
                # Review gate for policy publishing
                HookMatcher(matcher="publish_content", hooks=[review_gate_hook]),
            ],
            "PostToolUse": [
                HookMatcher(matcher=".*", hooks=[audit_post_tool, observatory_hook]),
            ],
        },
    )


async def run_query(prompt: str, max_turns: int = 50) -> str:
    """Run a single query through the Egeria orchestrator and return the result."""
    options = build_options(max_turns=max_turns)

    async with ClaudeSDKClient(options=options) as client:
        await client.query(prompt)

        result_parts = []
        async for message in client.receive_response():
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if isinstance(block, TextBlock):
                        result_parts.append(block.text)
            elif isinstance(message, ResultMessage):
                if message.result:
                    result_parts.append(message.result)

        return "\n".join(result_parts)


async def run_interactive() -> None:
    """Run the Egeria orchestrator in interactive mode."""
    options = build_options()

    print("Egeria Nonprofit — AI Alignment Research Platform")
    print("Type 'quit' or 'exit' to stop.\n")

    async with ClaudeSDKClient(options=options) as client:
        while True:
            try:
                user_input = input("egeria> ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nGoodbye!")
                break

            if user_input.lower() in ("quit", "exit", "q"):
                print("Goodbye!")
                break

            if not user_input:
                continue

            await client.query(user_input)
            async for message in client.receive_response():
                if isinstance(message, AssistantMessage):
                    for block in message.content:
                        if isinstance(block, TextBlock):
                            print(block.text)
                elif isinstance(message, ResultMessage):
                    if message.result:
                        print(message.result)

            print()
