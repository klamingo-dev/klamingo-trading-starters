"""LangGraph starter: Connect an analyst agent to Klamingo Streamable HTTP MCP.

Connects to `https://api.klamingo.dev/mcp` (Official MCP Registry ID:
`dev.klamingo/klamingo`, 7 tools) via `langchain-mcp-adapters` and runs a
point-in-time macro + SEC 8-K briefing with mandatory provenance citations.

Install:
    pip install langgraph langchain-mcp-adapters langchain-openai
    export KLAMINGO_API_KEY="klm_..."
    export OPENAI_API_KEY="sk-..."
"""

from __future__ import annotations

import asyncio
import os
from typing import Any

MCP_URL = "https://api.klamingo.dev/mcp"

SYSTEM_PROMPT = (
    "You are a quantitative macro analyst backed by Klamingo MCP (`dev.klamingo/klamingo`). "
    "Always specify explicit `time_mode` (`source_known` or `platform_known`), cite exact "
    "`series_id`, `observation_end`, `published_at`, `unit`, and `raw_sha256` prefix, "
    "and remember that 4/25 series (`us.bea.nipa.real_gdp_qoq_saar`, "
    "`us.bls.nfp.total_nonfarm_sa`, `us.bls.unemployment.rate_sa`, and "
    "`us.bls.cpi_u.all_items_sa`) carry strict `source_known` historical vintages "
    "while all 25/25 series support `platform_known`."
)


def build_mcp_client_config(api_key: str) -> dict[str, Any]:
    """Return `MultiServerMCPClient` Streamable HTTP configuration for Klamingo."""
    return {
        "klamingo": {
            "transport": "streamable_http",
            "url": MCP_URL,
            "headers": {
                "Authorization": f"Bearer {api_key}",
            },
        }
    }


async def run_analyst(question: str) -> str:
    from langchain_mcp_adapters.client import MultiServerMCPClient
    from langchain_openai import ChatOpenAI
    from langgraph.prebuilt import create_react_agent

    api_key = os.environ["KLAMINGO_API_KEY"]
    mcp_client = MultiServerMCPClient(build_mcp_client_config(api_key))
    tools = await mcp_client.get_tools()

    model = ChatOpenAI(model=os.environ.get("OPENAI_MODEL", "gpt-4.1-mini"), temperature=0)
    agent = create_react_agent(model=model, tools=tools, prompt=SYSTEM_PROMPT)

    result = await agent.ainvoke({"messages": [("user", question)]})
    final_msg = result["messages"][-1]
    return str(getattr(final_msg, "content", final_msg))


async def main() -> None:
    prompt = (
        "Compare the Q3 2026 BEA Real GDP revisions (`us.bea.nipa.real_gdp_qoq_saar`, "
        "`observation_end='2026-09-30'`) using `compare_revisions` with `time_mode='source_known'`, "
        "and fetch the latest WTI EIA + CFTC COT snapshot via `get_commodities_snapshot`."
    )
    answer = await run_analyst(prompt)
    print(answer)


if __name__ == "__main__":
    asyncio.run(main())
