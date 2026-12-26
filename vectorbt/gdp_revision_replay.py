"""VectorBT / Pandas starter: Strict `source_known` BEA Real GDP revision replay.

Demonstrates:
- Explicit `time_mode="source_known"` on `/v1/revisions` and `/v1/observations`.
- Replaying Q3 2026 Real GDP across official BEA release stages:
  Advance (3.4%, 2026-10-29T12:30:00Z) -> Second (4.3%, 2026-11-25T13:30:00Z) ->
  Third (4.3%, 2026-12-23T13:30:00Z, unchanged with `value_changed=false`).
- Deterministic replay pinning with `snapshot_id`, `correction_version`, and
  `query_policy_version="2026-12-24.v1"`.

Coverage note:
- Today 4/25 series (`us.bea.nipa.real_gdp_qoq_saar`, `us.bls.nfp.total_nonfarm_sa`,
  `us.bls.unemployment.rate_sa`, and `us.bls.cpi_u.all_items_sa`) carry verified
  strict `source_known` historical vintage archives; 25/25 series are available
  under `time_mode="platform_known"`.

Install:
    pip install "klamingo>=0.3.1" httpx pandas vectorbt
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

import httpx

BASE_URL = "https://api.klamingo.dev"
SERIES_ID = "us.bea.nipa.real_gdp_qoq_saar"
OBSERVATION_END = "2026-09-30"
QUERY_POLICY_VERSION = "2026-12-24.v1"

# Official Q3 2026 BEA release cutoffs (UTC)
CUTOFFS = (
    ("after_advance", "2026-10-29T13:00:00Z"),
    ("after_second", "2026-11-25T14:00:00Z"),
    ("after_third", "2026-12-24T08:10:00Z"),
)


@dataclass(frozen=True)
class ReplayFrame:
    label: str
    as_of: str
    snapshot_id: int | None
    correction_version: int | None
    query_policy_version: str
    revisions: list[dict[str, Any]]


def fetch_pinned_revisions(
    client: httpx.Client,
    *,
    as_of: str,
    snapshot_id: int | None = None,
    correction_version: int | None = None,
) -> dict[str, Any]:
    """Query `/v1/revisions` with explicit `time_mode="source_known"` and policy pin."""
    params: dict[str, Any] = {
        "series_id": SERIES_ID,
        "observation_end": OBSERVATION_END,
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


def build_point_in_time_signals(frames: list[ReplayFrame]) -> list[dict[str, Any]]:
    """Build non-lookahead macro regime signals from each point-in-time cutoff.

    In VectorBT, convert the returned rows into a DataFrame indexed by `as_of`
    and align to daily asset bars with `.reindex(price.index, method="ffill")`
    so each bar only sees the BEA estimate published on or before that timestamp.
    """
    rows: list[dict[str, Any]] = []
    for frame in frames:
        if not frame.revisions:
            continue
        latest = frame.revisions[-1]
        value = float(latest["value_numeric"])
        prev_value = (
            float(frame.revisions[-2]["value_numeric"])
            if len(frame.revisions) >= 2
            else None
        )
        surprise = None if prev_value is None else round(value - prev_value, 4)
        rows.append(
            {
                "label": frame.label,
                "as_of": frame.as_of,
                "vintage_stage": latest.get("vintage_stage"),
                "published_at": latest.get("published_at"),
                "value_numeric": value,
                "value_changed": latest.get("value_changed"),
                "revision_surprise_pp": surprise,
                # Example regime flag: positive growth acceleration signal
                "long_growth_regime": value >= 3.0 and (surprise is None or surprise >= 0.0),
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

    frames: list[ReplayFrame] = []
    pinned_snapshot: int | None = None
    pinned_correction: int | None = None

    with httpx.Client(base_url=BASE_URL, headers=headers, timeout=15.0) as client:
        for label, as_of in CUTOFFS:
            payload = fetch_pinned_revisions(
                client,
                as_of=as_of,
                snapshot_id=pinned_snapshot,
                correction_version=pinned_correction,
            )
            # Pin the first returned snapshot/correction pair for reproducible replays
            if pinned_snapshot is None:
                pinned_snapshot = payload.get("snapshot_id")
                pinned_correction = payload.get("correction_version")

            frames.append(
                ReplayFrame(
                    label=label,
                    as_of=as_of,
                    snapshot_id=payload.get("snapshot_id"),
                    correction_version=payload.get("correction_version"),
                    query_policy_version=payload.get(
                        "query_policy_version", QUERY_POLICY_VERSION
                    ),
                    revisions=payload.get("revisions", []),
                )
            )

    signals = build_point_in_time_signals(frames)
    for row in signals:
        print(
            f"{row['label']:14s} | stage={row['vintage_stage']!s:7s} | "
            f"gdp={row['value_numeric']:.1f}% | value_changed={row['value_changed']} | "
            f"surprise={row['revision_surprise_pp']} | snapshot={row['snapshot_id']}"
        )

    # Optional VectorBT integration if pandas + vectorbt are installed
    try:
        import pandas as pd
    except ImportError:
        return

    df = pd.DataFrame(signals)
    if not df.empty:
        df["as_of"] = pd.to_datetime(df["as_of"], utc=True)
        df = df.set_index("as_of")
        print("\nPoint-in-time signal frame ready for VectorBT alignment:")
        print(df[["vintage_stage", "value_numeric", "value_changed", "long_growth_regime"]])


if __name__ == "__main__":
    run_demo()
