"""QuantConnect LEAN starter: `platform_known` U.S. Net Liquidity custom data loader.

Demonstrates:
- Querying Klamingo's U.S. Net Liquidity accounting proxy
  (`Fed H.4.1 Total Assets - Treasury TGA - NY Fed ON RRP`, in `USD_MILLIONS`)
  with explicit `time_mode="platform_known"` and `alignment_mode="knowledge_date"`.
- Exposing a clean QuantConnect `PythonData`-style custom data class that can be
  dropped into a LEAN algorithm or run standalone locally to inspect the series.

Attribution:
- © Federal Reserve Bank of New York. Content from the New York Fed subject to
  the Terms of Use at https://www.newyorkfed.org/privacy/termsofuse.
- Net Liquidity is an accounting liquidity proxy calculated by Klamingo, not a
  price predictor and not endorsed by any federal agency.

Install:
    pip install "klamingo>=0.3.1"
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from klamingo import KlamingoClient

DEFAULT_AS_OF = "2026-12-24T21:00:00Z"


@dataclass
class UsNetLiquidityBar:
    """Standalone record mirroring a QuantConnect `PythonData` bar."""

    time: datetime
    end_time: datetime
    value: float
    delta_1w_usd_millions: float | None
    delta_4w_usd_millions: float | None
    delta_13w_usd_millions: float | None
    reserves_to_assets_pct: float | None
    is_partial_day: bool


def fetch_net_liquidity_rows(
    *,
    api_key: str,
    as_of: str = DEFAULT_AS_OF,
    limit: int = 90,
) -> dict[str, Any]:
    """Fetch knowledge-date aligned U.S. Net Liquidity via `klamingo>=0.3.1`."""
    with KlamingoClient(api_key=api_key) as client:
        return client.get_net_liquidity(
            as_of=as_of,
            time_mode="platform_known",
            alignment_mode="knowledge_date",
            calendar_timezone="America/New_York",
            allow_conservative_bounds=True,
            limit=limit,
        )


def parse_net_liquidity_series(payload: dict[str, Any]) -> list[UsNetLiquidityBar]:
    """Convert `/v1/derived/net-liquidity` rows into timestamped daily bars."""
    bars: list[UsNetLiquidityBar] = []
    for row in payload.get("series", []):
        day_str = row.get("date") or row.get("knowledge_date")
        level = row.get("net_liquidity_usd_millions")
        if not day_str or level is None:
            continue
        day_dt = datetime.fromisoformat(f"{day_str}T00:00:00")
        bars.append(
            UsNetLiquidityBar(
                time=day_dt,
                end_time=day_dt + timedelta(days=1),
                value=float(level),
                delta_1w_usd_millions=row.get("delta_1w_usd_millions"),
                delta_4w_usd_millions=row.get("delta_4w_usd_millions"),
                delta_13w_usd_millions=row.get("delta_13w_usd_millions"),
                reserves_to_assets_pct=row.get("reserves_to_assets_pct"),
                is_partial_day=bool(row.get("is_partial_day", False)),
            )
        )
    return bars


# --- QuantConnect LEAN PythonData pattern (copy into your LEAN project) ---
class KlamingoNetLiquidityData:
    """Drop-in template for `class KlamingoNetLiquidityData(PythonData):` in LEAN.

    In QuantConnect Cloud / LEAN, inherit from `AlgorithmImports.PythonData`,
    store your API key in ObjectStore or a private HTTPS proxy, and return a
    `SubscriptionDataSource(..., SubscriptionTransportMedium.RemoteFile)`.
    """

    @staticmethod
    def parse_json_line(line: str) -> UsNetLiquidityBar | None:
        if not line.strip():
            return None
        row = json.loads(line)
        day_dt = datetime.fromisoformat(f"{row['date']}T00:00:00")
        return UsNetLiquidityBar(
            time=day_dt,
            end_time=day_dt + timedelta(days=1),
            value=float(row["net_liquidity_usd_millions"]),
            delta_1w_usd_millions=row.get("delta_1w_usd_millions"),
            delta_4w_usd_millions=row.get("delta_4w_usd_millions"),
            delta_13w_usd_millions=row.get("delta_13w_usd_millions"),
            reserves_to_assets_pct=row.get("reserves_to_assets_pct"),
            is_partial_day=bool(row.get("is_partial_day", False)),
        )


def run_demo() -> None:
    api_key = os.environ["KLAMINGO_API_KEY"]
    payload = fetch_net_liquidity_rows(api_key=api_key, limit=30)
    bars = parse_net_liquidity_series(payload)
    print(
        f"time_mode={payload.get('time_mode')} alignment_mode={payload.get('alignment_mode')} "
        f"snapshot_id={payload.get('snapshot_id')} rows={len(bars)}"
    )
    for bar in bars[-5:]:
        print(
            f"{bar.time.date()} | net_liq=${bar.value:,.1f}M | "
            f"d4w={bar.delta_4w_usd_millions} | partial={bar.is_partial_day}"
        )


if __name__ == "__main__":
    run_demo()
