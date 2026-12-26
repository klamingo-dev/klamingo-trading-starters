"""OpenAI Agents SDK starter: Hosted Streamable HTTP MCP macro & SEC 8-K analyst.

Connects directly to `https://api.klamingo.dev/mcp` (`dev.klamingo/klamingo`,
7 tools) using `agents.mcp.MCPServerStreamableHttp`.

Install:
    pip install openai-agents
    export KLAMINGO_API_KEY="klm_..."
    export OPENAI_API_KEY="sk-..."
"""

from __future__ import annotations

import asyncio
import os

MCP_URL = "https://api.klamingo.dev/mcp"

INSTRUCTIONS = (
    "You are an institutional U.S. macro and SEC Form 8-K research assistant using "
    "Klamingo's hosted Streamable HTTP MCP server (`https://api.klamingo.dev/mcp`). "
    "Always pass explicit `time_mode` (`source_known` for strict BEA Real GDP vintage "
    "replays; `platform_known` for full 25/25 historical baselines). Never claim "
    "sub-minute SEC EDGAR delivery—Klamingo polls EDGAR every 2 minutes during active "
    "weekday hours (06:00-22:00 ET). Cite `series_id`, `observation_end`, `published_at`, "
    "`unit`, and the first 12 characters of `raw_sha256`."
)


async def run_agent(query: str) -> str:
    from agents import Agent, Runner
    from agents.mcp import MCPServerStreamableHttp

    api_key = os.environ["KLAMINGO_API_KEY"]

    async with MCPServerStreamableHttp(
        name="klamingo",
        params={
            "url": MCP_URL,
            "headers": {"Authorization": f"Bearer {api_key}"},
            "timeout": 20,
        },
        cache_tools_list=True,
    ) as klamingo_mcp:
        agent = Agent(
            name="Klamingo Macro & SEC 8-K Analyst",
            instructions=INSTRUCTIONS,
            model=os.environ.get("OPENAI_MODEL", "gpt-4.1-mini"),
            mcp_servers=[klamingo_mcp],
        )
        result = await Runner.run(agent, query)
        return str(result.final_output)


async def main() -> None:
    query = (
        "Call `get_net_liquidity_as_of` with `time_mode='platform_known'`, "
        "`alignment_mode='knowledge_date'`, and `limit=5`, plus `get_sec_8k_events` "
        "with `limit=5`. Summarize the latest 4-week liquidity impulse and any critical 8-K items."
    )
    output = await run_agent(query)
    print(output)


if __name__ == "__main__":
    asyncio.run(main())
