"""CFTC Semiweekly COT starter: 3-state completeness & zero-crossing signals.

Demonstrates:
- Explicit `time_mode="platform_known"` query on CFTC Disaggregated Managed Money
  net positioning (`us.cftc.cot.wti_managed_money_net` / `us.cftc.cot.natgas_managed_money_net`).
- Handling the December 2026 semiweekly CFTC COT release transition without
  assuming fixed 7-day spacing.
- Inspecting 3-state `coverage_complete`:
  - `True`: all due reports present.
  - `False`: a confirmed report is missing.
  - `None` (`schedule_unverified`): only tentative future/unverified schedule dates remain.
- Handling zero-crossing positioning transitions safely:
  when net contracts cross zero, `period_pct_change` is intentionally `None`,
  `pct_change_suppression_reason == "sign_change"`, and `position_transition`
  reports the cross direction while `period_delta` carries the exact contract change.

Install:
    pip install "klamingo>=0.3.1"
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

from klamingo import KlamingoClient

WTI_COT_SERIES = "us.cftc.cot.wti_managed_money_net"
NATGAS_COT_SERIES = "us.cftc.cot.natgas_managed_money_net"


@dataclass(frozen=True)
class CotSignalSummary:
    series_id: str
    latest_observation_end: str | None
    net_contracts: float | None
    cot_index_3y: float | None
    coverage_complete: bool | None
    coverage_status_label: str
    period_delta: float | None
    period_pct_change: float | None
    pct_change_suppression_reason: str | None
    position_transition: str | None
    signal_action: str


def interpret_cot_analytics(series_id: str, payload: dict[str, Any]) -> CotSignalSummary:
    """Safely classify COT positioning without dividing by zero or ignoring gaps."""
    observations = payload.get("observations", [])
    latest = observations[-1] if observations else {}
    analytics = payload.get("analytics") or {}

    coverage_complete = analytics.get("coverage_complete")
    if coverage_complete is True:
        coverage_label = "complete"
    elif coverage_complete is False:
        coverage_label = "missing_confirmed_report"
    else:
        coverage_label = "schedule_unverified"

    cot_index = analytics.get("cot_index_3y")
    period_delta = analytics.get("period_delta")
    period_pct_change = analytics.get("period_pct_change")
    suppression = analytics.get("pct_change_suppression_reason")
    transition = analytics.get("position_transition")

    # Never trade blindly on incomplete confirmed history or distorted pct changes
    if coverage_complete is False:
        action = "hold_missing_confirmed_cot_report"
    elif suppression == "sign_change" and transition:
        action = f"regime_flip:{transition}"
    elif cot_index is not None and cot_index >= 85.0:
        action = "crowded_long_watch"
    elif cot_index is not None and cot_index <= 15.0:
        action = "crowded_short_watch"
    else:
        action = "neutral"

    return CotSignalSummary(
        series_id=series_id,
        latest_observation_end=latest.get("observation_end"),
        net_contracts=(
            float(latest["value_numeric"])
            if latest.get("value_numeric") is not None
            else None
        ),
        cot_index_3y=float(cot_index) if cot_index is not None else None,
        coverage_complete=coverage_complete,
        coverage_status_label=coverage_label,
        period_delta=float(period_delta) if period_delta is not None else None,
        period_pct_change=(
            float(period_pct_change) if period_pct_change is not None else None
        ),
        pct_change_suppression_reason=suppression,
        position_transition=transition,
        signal_action=action,
    )


def run_demo() -> None:
    api_key = os.environ["KLAMINGO_API_KEY"]
    with KlamingoClient(api_key=api_key) as client:
        for series_id in (WTI_COT_SERIES, NATGAS_COT_SERIES):
            payload = client.get_observations(
                series_id,
                time_mode="platform_known",
                limit=10,
                include_analytics=True,
            )
            summary = interpret_cot_analytics(series_id, payload)
            print(
                f"{summary.series_id} | obs={summary.latest_observation_end} | "
                f"net={summary.net_contracts} | cot_3y={summary.cot_index_3y} | "
                f"coverage={summary.coverage_status_label} | delta={summary.period_delta} | "
                f"pct={summary.period_pct_change} ({summary.pct_change_suppression_reason}) | "
                f"transition={summary.position_transition} | action={summary.signal_action}"
            )


if __name__ == "__main__":
    run_demo()
