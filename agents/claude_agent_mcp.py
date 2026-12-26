"""Claude Agent SDK / Claude Code starter: Hosted Streamable HTTP MCP query.

Connects to `https://api.klamingo.dev/mcp` (`dev.klamingo/klamingo`, 7 tools)
using `claude-agent-sdk` with an explicit HTTP MCP server entry.

Equivalent one-command Claude Code CLI setup:
    claude mcp add --transport http klamingo https://api.klamingo.dev/mcp \
        --header "Authorization: Bearer $KLAMINGO_API_KEY"

Install:
    pip install claude-agent-sdk
    export KLAMINGO_API_KEY="klm_..."
    export ANTHROPIC_API_KEY="sk-ant-..."
"""

from __future__ import annotations

import asyncio
import os
from typing import Any

MCP_URL = "https://api.klamingo.dev/mcp"


def build_claude_mcp_servers(api_key: str) -> dict[str, Any]:
    """Return the Claude Agent SDK `mcp_servers` dictionary for Klamingo."""
    return {
        "klamingo": {
            "type": "http",
            "url": MCP_URL,
            "headers": {
                "Authorization": f"Bearer {api_key}",
            },
        }
    }


async def run_claude_briefing(prompt: str) -> None:
    from claude_agent_sdk import ClaudeAgentOptions, query

    api_key = os.environ["KLAMINGO_API_KEY"]
    options = ClaudeAgentOptions(
        mcp_servers=build_claude_mcp_servers(api_key),
        allowed_tools=[
            "mcp__klamingo__list_datasets",
            "mcp__klamingo__get_macro_as_of",
            "mcp__klamingo__compare_revisions",
            "mcp__klamingo__get_sec_8k_events",
            "mcp__klamingo__get_fed_policy_events",
            "mcp__klamingo__get_commodities_snapshot",
            "mcp__klamingo__get_net_liquidity_as_of",
        ],
        system_prompt=(
            "Use Klamingo MCP (`dev.klamingo/klamingo`). Always pass explicit `time_mode` "
            "(`source_known` or `platform_known`) and cite `series_id`, `observation_end`, "
            "`published_at`, `unit`, and `raw_sha256` prefix in every answer."
        ),
    )

    async for message in query(prompt=prompt, options=options):
        print(message)


async def main() -> None:
    prompt = (
        "Use `compare_revisions` on `us.bea.nipa.real_gdp_qoq_saar` for "
        "`observation_end='2026-09-30'` with `time_mode='source_known'`, "
        "and verify whether the Third Estimate changed the value (`value_changed`)."
    )
    await run_claude_briefing(prompt)


if __name__ == "__main__":
    asyncio.run(main())
