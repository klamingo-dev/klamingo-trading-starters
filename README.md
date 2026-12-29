# Klamingo Trading Starters

Runnable, point-in-time U.S. macro, Treasury/Fed liquidity, CFTC COT positioning, and SEC Form 8-K trading starters and Jupyter notebooks for **VectorBT**, **NautilusTrader**, **QuantConnect**, **LangGraph**, **OpenAI Agents SDK**, and **Claude Agent SDK**.

Powered by the **Klamingo API** (`https://api.klamingo.dev`) and hosted Streamable HTTP MCP server (`https://api.klamingo.dev/mcp`, Official MCP Registry ID `dev.klamingo/klamingo`).

## Quick Links

- **Live Portal & Instant Free Sandbox Key:** https://api.klamingo.dev/#sandbox (Free Frozen Sandbox `sandbox-2026-12-v1`: `9` instant calls/month with no card, `100` calls/month after free Email-OTP verification + optional one-time **72-hour / 100-call Live Data Trial** at https://api.klamingo.dev/portal; discovery, `422` validation errors, and `403 LIVE_DATA_REQUIRES_UPGRADE` prompts consume `0` calls)
- **Full LLM Implementation Manual:** https://api.klamingo.dev/llms-full.txt
- **Interactive Docs & OpenAPI 3.1:** https://api.klamingo.dev/docs · https://api.klamingo.dev/openapi.json
- **Official SDKs:** `pip install "klamingo>=0.3.3"` · `npm install @klamingo/sdk@^0.3.3` ([klamingo-dev/klamingo-sdk](https://github.com/klamingo-dev/klamingo-sdk))
- **MCP Configs & Bridge:** [klamingo-dev/klamingo-mcp](https://github.com/klamingo-dev/klamingo-mcp)

## 3-Line Quickstart (Zero Credit Card)

```bash
pip install "klamingo>=0.3.3" pandas
curl -sS -X POST https://api.klamingo.dev/v1/keys/sandbox -H "Content-Type: application/json" -d '{"email":"you@domain.com","org_name":"Research"}'
export KLAMINGO_API_KEY="klm_sbx_..."
```

> **Frozen Sandbox (`sandbox-2026-12-v1`) vs Live Data:** Free Sandbox keys replay the pinned, reproducible **`sandbox-2026-12-v1`** edition (`snapshot_id=878`, `correction_version=4`, cutoff `2026-12-28T23:30:00Z`, `query_policy_version="2026-12-24.v1"`). All 3 starter notebooks below run end-to-end in **8 total calls** — fitting inside a single unverified 9-call Instant Sandbox key. When you need continuously updated releases after the cutoff, verify your email in the [Developer Portal](https://api.klamingo.dev/portal) for a one-time **72-hour / 100-call Live Data Trial**, or upgrade to **Builder (`$19/mo` personal/internal research)**, **Commercial Single-Domain (`$39/mo`)**, or **Pro (`$79/mo` commercial + webhooks)** at https://api.klamingo.dev/#pricing.

## Runnable Starter Notebooks (`notebooks/`, Frozen Sandbox `sandbox-2026-12-v1`)

| Notebook | Topic | Series Used | API Calls | Free Sandbox Runnable |
| :--- | :--- | :--- | :---: | :---: |
| [`notebooks/01_q3_2026_gdp_three_stage_replay.ipynb`](notebooks/01_q3_2026_gdp_three_stage_replay.ipynb) | Q3 2026 BEA Real GDP 3-stage revision replay (`3.4% → 4.3% → 4.3%`, `value_changed=false`) vs naive look-ahead | `us.bea.nipa.real_gdp_qoq_saar` | `2` | Yes (`sandbox-2026-12-v1`) |
| [`notebooks/02_oct_2026_nfp_revision_leak_backtest.ipynb`](notebooks/02_oct_2026_nfp_revision_leak_backtest.ipynb) | Oct 2026 BLS Nonfarm Payrolls revision leak (`+165k → +144k`) & `+150k` regime-threshold flip | `us.bls.nfp.total_nonfarm_sa` | `2` | Yes (`sandbox-2026-12-v1`) |
| [`notebooks/03_nov_2026_cpi_provenance_and_net_liquidity.ipynb`](notebooks/03_nov_2026_cpi_provenance_and_net_liquidity.ipynb) | Independent `klamingo.cpi-row.v1` SHA-256 verification on Nov 2026 CPI + Dec 28 H.4.1 U.S. Net Liquidity replay (`5,876,304M → 5,884,688M`) | `us.bls.cpi_u.all_items_sa`, `us.fed.h41.total_assets`, `us.treasury.dts.tga_closing_balance`, `us.fed.nyfed.on_rrp_balance` | `4` | Yes (`sandbox-2026-12-v1`) |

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

## Script Starter Catalog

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
pip install -r requirements.txt
# Optional framework extras depending on which starter you run:
# pip install vectorbt fastapi uvicorn langgraph langchain-mcp-adapters openai-agents claude-agent-sdk
```

Set your API key before running any starter:

```bash
export KLAMINGO_API_KEY="klm_..."
```

## Attribution & Support

- © Federal Reserve Bank of New York. Content from the New York Fed subject to the Terms of Use at https://www.newyorkfed.org/privacy/termsofuse.
- Normalized datasets, revision chains, and derived analytics are independent Klamingo calculations and are not endorsed by any U.S. federal agency.
- Questions or starter requests: support@klamingo.dev
