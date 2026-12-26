# Klamingo Trading Starters

Runnable, point-in-time U.S. macro, Treasury/Fed liquidity, CFTC COT positioning, and SEC Form 8-K trading starters for **VectorBT**, **NautilusTrader**, **QuantConnect**, **LangGraph**, **OpenAI Agents SDK**, and **Claude Agent SDK**.

Powered by the **Klamingo API** (`https://api.klamingo.dev`) and hosted Streamable HTTP MCP server (`https://api.klamingo.dev/mcp`, Official MCP Registry ID `dev.klamingo/klamingo`).

## Quick Links

- **Live Portal & Instant Free Sandbox Key:** https://api.klamingo.dev/#sandbox (`9` instant calls/month; `100` calls/month after free Email-OTP verification at https://api.klamingo.dev/portal; discovery & validation errors consume `0` calls)
- **Full LLM Implementation Manual:** https://api.klamingo.dev/llms-full.txt
- **Interactive Docs & OpenAPI 3.1:** https://api.klamingo.dev/docs · https://api.klamingo.dev/openapi.json
- **Official SDKs:** `pip install "klamingo>=0.3.2"` · `npm install @klamingo/sdk@^0.3.2` ([klamingo-dev/klamingo-sdk](https://github.com/klamingo-dev/klamingo-sdk))
- **MCP Configs & Bridge:** [klamingo-dev/klamingo-mcp](https://github.com/klamingo-dev/klamingo-mcp)

## Honest Coverage & Replay Contract (`query_policy_version="2026-12-24.v1"`)

- **Catalog Scope:** `25` normalized numerical time series across `10` primary U.S. federal and SEC sources, plus structured SEC Form 8-K/8-K/A and Federal Reserve Board/FOMC event feeds.
- **Explicit `time_mode` Required:** Always pass explicit `time_mode="source_known"` or `time_mode="platform_known"` whenever specifying `as_of` or `allow_conservative_bounds=true` on `/v1/observations` and `/v1/revisions` (omitting `time_mode` returns HTTP `422 TIME_MODE_REQUIRED` at `0` quota cost).
- **Strict `source_known` Historical Vintage Archive:** `4/25` series today:
  - `us.bea.nipa.real_gdp_qoq_saar` (BEA Real GDP, from `2002-03-31`, backed by official BEA Advance/Second/Third release archives—e.g. Q3 2026: `3.4% -> 4.3% -> 4.3%`, with unchanged Third estimate carrying `value_changed=false`)
  - `us.bls.nfp.total_nonfarm_sa` (BLS Total Nonfarm Payrolls, SA, thousands, from `2024-01-31`, backed by official `bls.gov` Employment Situation archives—e.g. Oct 2026: `159,293k` `+165k` → `159,215k` `+144k`)
  - `us.bls.unemployment.rate_sa` (BLS Civilian Unemployment Rate, SA, percent, from `2024-01-31`, backed by official `bls.gov` Employment Situation archives—e.g. Nov 2026: `4.0%`)
  - `us.bls.cpi_u.all_items_sa` (BLS CPI-U All Items, SA, `INDEX_1982_84_100`, 2025–2026 cross-verified official `bls.gov` news release HTML + supplemental `cpi-u-YYYYMM.xlsx` archives, including annual February seasonal-adjustment revisions—e.g. `2025-11-30`: `325.031` → `325.063`; Oct/Nov 2026: `337.476` / `337.196`)
- **Automatic Release-Day BLS Capture:** Monthly official `bls.gov` Employment Situation (`empsit.htm`) and CPI (`cpi.htm` + `cpi-u-YYYYMM.xlsx`) capture runs automatically alongside bulk API ingestion so new releases land as `original_release_verified=True`.
- **`platform_known` Coverage:** `25/25` numerical series across all `10` primary federal/SEC sources; the remaining `21/25` series stay honestly tagged `latest_revised_only` until their official archive pilots ship.
- **SEC Form 8-K Polling Cadence:** Klamingo polls SEC EDGAR every **2 minutes** during active weekday hours (`06:00`–`22:00` ET). Source-to-publication and publication-to-availability intervals are tracked separately; this feed is built for research, event-driven alerting, and systematic workflows—not sub-minute or HFT execution.
- **Net Liquidity Accounting Proxy:** `Fed H.4.1 Total Assets - Treasury TGA - NY Fed ON RRP` in `USD_MILLIONS` (defaults to `alignment_mode="knowledge_date"` and `allow_conservative_bounds=True`).

## Starter Catalog

| Directory / File | Framework / Pattern | What It Demonstrates |
| :--- | :--- | :--- |
| [`vectorbt/gdp_revision_replay.py`](vectorbt/gdp_revision_replay.py) | VectorBT / Pandas | Strict `source_known` Q3 2026 3-stage Real GDP replay (`3.4% -> 4.3% -> 4.3%`, `value_changed=false`), `snapshot_id` + `correction_version` + `query_policy_version="2026-12-24.v1"` pinning |
| [`vectorbt/nfp_revision_replay.py`](vectorbt/nfp_revision_replay.py) | VectorBT / Pandas | Strict `source_known` Oct 2026 BLS Nonfarm Payrolls (`159,293k` `+165k` → `159,215k` `+144k`) & Nov 2026 Unemployment Rate (`4.0%`) replay with `published_monthly_change` & `snapshot_id` pinning |
| [`vectorbt/cpi_revision_replay.py`](vectorbt/cpi_revision_replay.py) | VectorBT / Pandas | Strict `source_known` Feb 2026 BLS CPI-U annual seasonal-adjustment revision (`2025-11-30`: `325.031` → `325.063`) & Nov 2026 print (`337.196`) replay via `compare_revisions` & `query_policy_version="2026-12-24.v1"` |
| [`nautilustrader/sec_8k_webhook_adapter.py`](nautilustrader/sec_8k_webhook_adapter.py) | NautilusTrader / FastAPI | Constant-time HMAC-SHA256 verified SEC 8-K (`Item 1.01`, `2.02`, `5.02`) webhook receiver + idempotent delivery/revision handling |
| [`quantconnect/us_net_liquidity_data.py`](quantconnect/us_net_liquidity_data.py) | QuantConnect LEAN / Python | `platform_known` U.S. Net Liquidity (`H.4.1 - TGA - ON RRP`) custom data loader with `knowledge_date` alignment |
| [`cftc/semiweekly_cot_signals.py`](cftc/semiweekly_cot_signals.py) | Quantitative Python | Dec 2026 semiweekly CFTC COT handling, 3-state `coverage_complete` (`true` / `false` / `null` `schedule_unverified`), and zero-crossing `position_transition` (`period_pct_change=null`) |
| [`agents/langgraph_mcp_analyst.py`](agents/langgraph_mcp_analyst.py) | LangGraph + MCP | Connecting a LangGraph agent to hosted Streamable HTTP MCP (`https://api.klamingo.dev/mcp`) |
| [`agents/openai_agents_mcp.py`](agents/openai_agents_mcp.py) | OpenAI Agents SDK | Streamable HTTP MCP macro & SEC 8-K analyst using `MCPServerStreamableHttp` |
| [`agents/claude_agent_mcp.py`](agents/claude_agent_mcp.py) | Claude Agent SDK / Claude Code | Programmatic MCP query against `https://api.klamingo.dev/mcp` with dual-time citation checks |

## Installation

```bash
pip install "klamingo>=0.3.2" httpx
# Optional framework extras depending on which starter you run:
# pip install pandas vectorbt fastapi uvicorn langgraph langchain-mcp-adapters openai-agents claude-agent-sdk
```

Set your API key before running any starter:

```bash
export KLAMINGO_API_KEY="klm_..."
```

## Attribution & Support

- © Federal Reserve Bank of New York. Content from the New York Fed subject to the Terms of Use at https://www.newyorkfed.org/privacy/termsofuse.
- Normalized datasets, revision chains, and derived analytics are independent Klamingo calculations and are not endorsed by any U.S. federal agency.
- Questions or starter requests: support@klamingo.dev
