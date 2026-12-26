"""VectorBT / Pandas starter: Strict `source_known` BLS Nonfarm Payrolls & Unemployment Rate replay.

Demonstrates:
- Explicit `time_mode="source_known"` on `/v1/observations` and `/v1/revisions`.
- Replaying Oct 2026 Total Nonfarm Payrolls (`us.bls.nfp.total_nonfarm_sa`) from
  official `bls.gov` Employment Situation archives without look-ahead bias:
  - `as_of=2026-11-15T00:00:00Z` -> `159,293` thousand (`published_monthly_change="+165"`,
    `vintage_stage="advance"`, `published_at="2026-11-06T13:30:00Z"`).
  - `as_of=2026-12-10T00:00:00Z` -> `159,215` thousand (`published_monthly_change="+144"`,
    `vintage_stage="second"`, `published_at="2026-12-04T13:30:00Z"`).
- Pairing with Nov 2026 Civilian Unemployment Rate (`us.bls.unemployment.rate_sa` = `4.0%`).
- Deterministic replay pinning via `snapshot_id`, `correction_version`, and
  `query_policy_version="2026-12-24.v1"`.

Coverage note:
- Today 4/25 series (`us.bea.nipa.real_gdp_qoq_saar` from `2002-03-31`,
  `us.bls.nfp.total_nonfarm_sa` and `us.bls.unemployment.rate_sa` from `2024-01-31`,
  and `us.bls.cpi_u.all_items_sa` across 2025-2026 official HTML + XLSX archives)
  carry verified strict `source_known` historical vintage archives; 25/25 series are
  available under `time_mode="platform_known"`.

Install:
    pip install "klamingo>=0.3.1" httpx pandas vectorbt
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

import httpx

BASE_URL = "https://api.klamingo.dev"
NFP_SERIES_ID = "us.bls.nfp.total_nonfarm_sa"
UNRATE_SERIES_ID = "us.bls.unemployment.rate_sa"
OCT_2026_PERIOD = "2026-10-31"
NOV_2026_PERIOD = "2026-11-30"
QUERY_POLICY_VERSION = "2026-12-24.v1"

# Official Employment Situation cutoffs (08:30 ET = 13:30 UTC in EST)
NFP_CUTOFFS = (
    ("after_oct_advance", "2026-11-15T00:00:00Z"),
    ("after_oct_second", "2026-12-10T00:00:00Z"),
)


@dataclass(frozen=True)
class LaborReplayFrame:
    label: str
    as_of: str
    nfp_observation: dict[str, Any]
    unrate_observation: dict[str, Any] | None
    snapshot_id: int | None
    correction_version: int | None
    query_policy_version: str


def fetch_strict_observations(
    client: httpx.Client,
    *,
    series_id: str,
    as_of: str,
    snapshot_id: int | None = None,
    correction_version: int | None = None,
) -> dict[str, Any]:
    """Query `/v1/observations` with explicit `time_mode="source_known"` and policy pin."""
    params: dict[str, Any] = {
        "series_id": series_id,
        "time_mode": "source_known",
        "as_of": as_of,
        "query_policy_version": QUERY_POLICY_VERSION,
        "limit": 50,
    }
    if snapshot_id is not None:
        params["snapshot_id"] = snapshot_id
    if correction_version is not None:
        params["correction_version"] = correction_version

    resp = client.get("/v1/observations", params=params)
    resp.raise_for_status()
    return resp.json()


def fetch_pinned_nfp_revisions(
    client: httpx.Client,
    *,
    observation_end: str,
    as_of: str,
    snapshot_id: int | None = None,
    correction_version: int | None = None,
) -> dict[str, Any]:
    """Inspect the full append-only revision chain for a single payrolls month."""
    params: dict[str, Any] = {
        "series_id": NFP_SERIES_ID,
        "observation_end": observation_end,
        "time_mode": "source_known",
        "as_of": as_of,
        "query_policy_version": QUERY_POLICY_VERSION,
    }
    if snapshot_id is not None:
        params["snapshot_id"] = snapshot_id
    if correction_version is not None:
        params["correction_version"] = correction_version

    resp = client.get("/v1/revisions", params=params)
    resp.raise_for_status()
    return resp.json()


def build_labor_regime_signals(frames: list[LaborReplayFrame]) -> list[dict[str, Any]]:
    """Convert point-in-time labor prints into non-lookahead VectorBT-ready signals.

    Uses `published_monthly_change` directly as reported in each official BLS release
    rather than differencing levels across mismatched vintages.
    """
    rows: list[dict[str, Any]] = []
    for frame in frames:
        nfp = frame.nfp_observation
        unrate = frame.unrate_observation
        monthly_change_k = (
            float(nfp["published_monthly_change"])
            if nfp.get("published_monthly_change") is not None
            else None
        )
        unrate_pct = float(unrate["value_numeric"]) if unrate is not None else None
        rows.append(
            {
                "label": frame.label,
                "as_of": frame.as_of,
                "observation_end": nfp["observation_end"],
                "nfp_level_k": float(nfp["value_numeric"]),
                "published_monthly_change_k": monthly_change_k,
                "vintage_stage": nfp.get("vintage_stage"),
                "published_at": nfp.get("published_at"),
                "unemployment_rate_pct": unrate_pct,
                # Example labor-strength filter: >= +150k jobs and unemployment <= 4.2%
                "strong_labor_regime": (
                    monthly_change_k is not None
                    and monthly_change_k >= 150.0
                    and (unrate_pct is None or unrate_pct <= 4.2)
                ),
                "snapshot_id": frame.snapshot_id,
                "correction_version": frame.correction_version,
                "query_policy_version": frame.query_policy_version,
            }
        )
    return rows


def run_demo() -> None:
    api_key = os.environ["KLAMINGO_API_KEY"]
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json",
    }

    frames: list[LaborReplayFrame] = []
    with httpx.Client(base_url=BASE_URL, headers=headers, timeout=15.0) as client:
        for label, cutoff in NFP_CUTOFFS:
            nfp_payload = fetch_strict_observations(client, series_id=NFP_SERIES_ID, as_of=cutoff)
            snap_id = nfp_payload.get("snapshot_id")
            corr_ver = nfp_payload.get("correction_version")

            # Re-query pinned to the exact snapshot_id + correction_version for deterministic audit
            pinned_nfp = fetch_strict_observations(
                client,
                series_id=NFP_SERIES_ID,
                as_of=cutoff,
                snapshot_id=snap_id,
                correction_version=corr_ver,
            )
            oct_nfp = next(
                r for r in pinned_nfp["observations"] if r["observation_end"] == OCT_2026_PERIOD
            )

            pinned_unrate = fetch_strict_observations(
                client,
                series_id=UNRATE_SERIES_ID,
                as_of=cutoff,
                snapshot_id=snap_id,
                correction_version=corr_ver,
            )
            latest_unrate = (
                next(
                    (
                        r
                        for r in pinned_unrate["observations"]
                        if r["observation_end"] == NOV_2026_PERIOD
                    ),
                    pinned_unrate["observations"][-1] if pinned_unrate["observations"] else None,
                )
            )
            frames.append(
                LaborReplayFrame(
                    label=label,
                    as_of=cutoff,
                    nfp_observation=oct_nfp,
                    unrate_observation=latest_unrate,
                    snapshot_id=snap_id,
                    correction_version=corr_ver,
                    query_policy_version=pinned_nfp.get(
                        "query_policy_version", QUERY_POLICY_VERSION
                    ),
                )
            )

        revisions = fetch_pinned_nfp_revisions(
            client,
            observation_end=OCT_2026_PERIOD,
            as_of="2026-12-10T00:00:00Z",
        )

    signals = build_labor_regime_signals(frames)
    print("Oct 2026 NFP & Nov 2026 Unemployment Strict Replay:")
    for row in signals:
        print(
            f"  [{row['label']}] as_of={row['as_of']} | stage={row['vintage_stage']} | "
            f"level={row['nfp_level_k']:,.0f}k | change={row['published_monthly_change_k']:+.0f}k | "
            f"unrate={row['unemployment_rate_pct']}% | regime={row['strong_labor_regime']} | "
            f"snapshot={row['snapshot_id']}"
        )

    print(
        f"\nAppend-only Oct 2026 NFP revisions (snapshot={revisions.get('snapshot_id')}, "
        f"policy={revisions.get('query_policy_version')}):"
    )
    for rev in revisions.get("revisions", []):
        print(
            f"  - {rev.get('vintage_stage')}: {rev.get('value_numeric')}k "
            f"(published_monthly_change={rev.get('published_monthly_change')}, "
            f"published_at={rev.get('published_at')}, value_changed={rev.get('value_changed')})"
        )


if __name__ == "__main__":
    run_demo()
