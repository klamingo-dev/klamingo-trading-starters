"""VectorBT / Pandas starter: Strict `source_known` BLS CPI-U seasonal-adjustment revision replay.

Demonstrates:
- Explicit `time_mode="source_known"` on `/v1/observations` and `/v1/revisions`.
- Replaying the February 2026 BLS annual seasonal-adjustment factor revision on
  `us.bls.cpi_u.all_items_sa` (`INDEX_1982_84_100`) without look-ahead bias:
  - `as_of=2026-02-01T00:00:00Z` -> `2025-11-30` is `325.031`
    (`vintage_stage="advance"`, `published_at="2025-12-18T13:30:00Z"`).
  - `as_of=2026-03-01T00:00:00Z` -> `2025-11-30` revises to `325.063`
    (`vintage_stage="annual_revision"`, `published_at="2026-02-13T13:30:00Z"`).
- Fetching late-2026 verified releases (`as_of=2026-12-15T00:00:00Z`):
  - Oct 2026 (`2026-10-31`) = `337.476` (`published_at="2026-11-10T13:30:00Z"`).
  - Nov 2026 (`2026-11-30`) = `337.196` (`published_at="2026-12-10T13:30:00Z"`).
- Deterministic replay pinning via `snapshot_id`, `correction_version`, and
  `query_policy_version="2026-12-24.v1"`, plus MCP `compare_revisions` equivalence.

Coverage note:
- Today 4/25 series (`us.bea.nipa.real_gdp_qoq_saar` from `2002-03-31`,
  `us.bls.nfp.total_nonfarm_sa` and `us.bls.unemployment.rate_sa` from `2024-01-31`,
  and `us.bls.cpi_u.all_items_sa` across 2025-2026 official HTML + `cpi-u-YYYYMM.xlsx`
  archives) carry verified strict `source_known` historical vintage archives;
  25/25 series are available under `time_mode="platform_known"`.

Install:
    pip install "klamingo>=0.3.1" httpx pandas vectorbt
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

import httpx

BASE_URL = "https://api.klamingo.dev"
CPI_SERIES_ID = "us.bls.cpi_u.all_items_sa"
NOV_2025_PERIOD = "2025-11-30"
OCT_2026_PERIOD = "2026-10-31"
NOV_2026_PERIOD = "2026-11-30"
QUERY_POLICY_VERSION = "2026-12-24.v1"

# Cutoffs spanning the Feb 13, 2026 annual seasonal-adjustment update & Nov 2026 release
CPI_CUTOFFS = (
    ("before_feb_2026_sa", "2026-02-01T00:00:00Z", NOV_2025_PERIOD),
    ("after_feb_2026_sa", "2026-03-01T00:00:00Z", NOV_2025_PERIOD),
    ("after_nov_2026_print", "2026-12-15T00:00:00Z", NOV_2026_PERIOD),
)


@dataclass(frozen=True)
class CpiReplayFrame:
    label: str
    as_of: str
    observation: dict[str, Any]
    snapshot_id: int | None
    correction_version: int | None
    query_policy_version: str


def fetch_strict_cpi_observations(
    client: httpx.Client,
    *,
    as_of: str,
    snapshot_id: int | None = None,
    correction_version: int | None = None,
) -> dict[str, Any]:
    """Query `/v1/observations` with explicit `time_mode="source_known"` and policy pin."""
    params: dict[str, Any] = {
        "series_id": CPI_SERIES_ID,
        "time_mode": "source_known",
        "as_of": as_of,
        "query_policy_version": QUERY_POLICY_VERSION,
        "limit": 100,
    }
    if snapshot_id is not None:
        params["snapshot_id"] = snapshot_id
    if correction_version is not None:
        params["correction_version"] = correction_version

    resp = client.get("/v1/observations", params=params)
    resp.raise_for_status()
    return resp.json()


def compare_revisions(
    client: httpx.Client,
    *,
    observation_end: str,
    as_of: str,
    snapshot_id: int | None = None,
    correction_version: int | None = None,
) -> dict[str, Any]:
    """Fetch the append-only revision chain (`/v1/revisions`) matching MCP `compare_revisions`."""
    params: dict[str, Any] = {
        "series_id": CPI_SERIES_ID,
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


def build_inflation_signals(frames: list[CpiReplayFrame]) -> list[dict[str, Any]]:
    """Build point-in-time CPI-U signal rows ready for VectorBT bar alignment."""
    rows: list[dict[str, Any]] = []
    for frame in frames:
        obs = frame.observation
        rows.append(
            {
                "label": frame.label,
                "as_of": frame.as_of,
                "observation_end": obs["observation_end"],
                "cpi_u_index": float(obs["value_numeric"]),
                "vintage_stage": obs.get("vintage_stage"),
                "published_at": obs.get("published_at"),
                "acquisition_method": obs.get("acquisition_method"),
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

    frames: list[CpiReplayFrame] = []
    with httpx.Client(base_url=BASE_URL, headers=headers, timeout=15.0) as client:
        for label, cutoff, period in CPI_CUTOFFS:
            payload = fetch_strict_cpi_observations(client, as_of=cutoff)
            snap_id = payload.get("snapshot_id")
            corr_ver = payload.get("correction_version")

            # Re-query pinned to the returned snapshot_id + correction_version for audit replay
            pinned = fetch_strict_cpi_observations(
                client,
                as_of=cutoff,
                snapshot_id=snap_id,
                correction_version=corr_ver,
            )
            obs = next(r for r in pinned["observations"] if r["observation_end"] == period)
            frames.append(
                CpiReplayFrame(
                    label=label,
                    as_of=cutoff,
                    observation=obs,
                    snapshot_id=snap_id,
                    correction_version=corr_ver,
                    query_policy_version=pinned.get("query_policy_version", QUERY_POLICY_VERSION),
                )
            )

        revisions = compare_revisions(
            client,
            observation_end=NOV_2025_PERIOD,
            as_of="2026-03-01T00:00:00Z",
        )

    signals = build_inflation_signals(frames)
    print("Strict source_known BLS CPI-U Replay (Feb 2026 SA Revision + Nov 2026 Print):")
    for row in signals:
        print(
            f"  [{row['label']:20s}] as_of={row['as_of']} | period={row['observation_end']} | "
            f"cpi_u={row['cpi_u_index']:.3f} | stage={row['vintage_stage']!s:15s} | "
            f"published_at={row['published_at']} | snapshot={row['snapshot_id']}"
        )

    print(
        f"\nAppend-only 2025-11-30 CPI-U revisions (snapshot={revisions.get('snapshot_id')}, "
        f"policy={revisions.get('query_policy_version')}):"
    )
    for rev in revisions.get("revisions", []):
        print(
            f"  - {rev.get('vintage_stage')}: {rev.get('value_numeric')} "
            f"(published_at={rev.get('published_at')}, value_changed={rev.get('value_changed')})"
        )

    # Optional Pandas / VectorBT alignment if installed
    try:
        import pandas as pd
    except ImportError:
        return

    df = pd.DataFrame(signals)
    if not df.empty:
        df["as_of"] = pd.to_datetime(df["as_of"], utc=True)
        df = df.set_index("as_of")
        print("\nPoint-in-time CPI-U frame ready for VectorBT alignment:")
        print(df[["observation_end", "cpi_u_index", "vintage_stage", "published_at"]])


if __name__ == "__main__":
    run_demo()
