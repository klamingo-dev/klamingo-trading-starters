"""NautilusTrader / FastAPI starter: SEC Form 8-K HMAC-SHA256 webhook receiver.

Demonstrates:
- Constant-time HMAC-SHA256 verification of `X-Klamingo-Signature` via
  `klamingo.verify_klamingo_signature` (`klamingo>=0.3.1`).
- Filtering high-materiality SEC Form 8-K / 8-K/A items (`1.01`, `2.02`, `5.02`).
- Idempotent delivery deduplication (`X-Klamingo-Delivery-Id` / `event_id`) and
  amendment revision tracking (`is_amendment`, `prior_8k_accession`).
- Translating verified filings into a NautilusTrader-compatible custom event
  object (`Sec8kSignalEvent`) for strategy message-bus publishing.

Cadence note:
- Klamingo polls SEC EDGAR every 2 minutes during active weekday hours
  (06:00-22:00 ET). Source-to-publication and publication-to-availability
  intervals are tracked separately; treat this feed as structured event-driven
  research/alerting data rather than sub-minute or HFT execution infrastructure.

Run:
    pip install "klamingo>=0.3.1" fastapi uvicorn
    export KLAMINGO_WEBHOOK_SECRET="whsec_..."
    uvicorn nautilustrader.sec_8k_webhook_adapter:app --port 8080
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Request

from klamingo import verify_klamingo_signature

TARGET_ITEMS = frozenset({"1.01", "2.02", "5.02"})
SIGNATURE_TOLERANCE_SECONDS = 300


@dataclass(frozen=True)
class Sec8kSignalEvent:
    """Normalized event payload ready for a NautilusTrader Strategy/Actor bus."""

    event_id: str
    delivery_id: str
    ticker: str | None
    cik: str | None
    form_type: str
    item_codes: tuple[str, ...]
    materiality_tier: str
    market_session: str | None
    is_amendment: bool
    prior_8k_accession: str | None
    published_at: str | None
    available_at: str | None
    evidence_url: str | None


class IdempotentEventStore:
    """In-memory deduplication + revision tracker (replace with Redis/Postgres in prod)."""

    def __init__(self) -> None:
        self._seen_deliveries: set[str] = set()
        self._latest_by_accession: dict[str, Sec8kSignalEvent] = {}

    def record(self, event: Sec8kSignalEvent, accession_key: str) -> str:
        if event.delivery_id in self._seen_deliveries:
            return "duplicate_delivery"
        self._seen_deliveries.add(event.delivery_id)

        prior = self._latest_by_accession.get(accession_key)
        self._latest_by_accession[accession_key] = event
        if event.is_amendment or prior is not None:
            return "amendment_or_revision"
        return "new_filing"


app = FastAPI(title="Klamingo SEC 8-K Webhook Adapter for NautilusTrader")
STORE = IdempotentEventStore()


def dispatch_to_nautilus_bus(event: Sec8kSignalEvent, state: str) -> None:
    """Hook for publishing `Sec8kSignalEvent` onto NautilusTrader's `MessageBus`.

    Inside a live NautilusTrader `Actor` or `TradingNode`, replace this stub with:
        self.msgbus.publish(topic=f"klamingo.sec8k.{event.ticker or 'UNKNOWN'}", msg=event)
    """
    print(
        f"[nautilus-bus] state={state} ticker={event.ticker} form={event.form_type} "
        f"items={list(event.item_codes)} tier={event.materiality_tier} "
        f"amendment={event.is_amendment} prior={event.prior_8k_accession}"
    )


@app.post("/webhooks/klamingo/sec-8k")
async def receive_sec_8k_webhook(
    request: Request,
    x_klamingo_signature: str = Header(default=""),
    x_klamingo_delivery_id: str = Header(default=""),
) -> dict[str, Any]:
    secret = os.environ.get("KLAMINGO_WEBHOOK_SECRET", "")
    if not secret:
        raise HTTPException(status_code=500, detail="KLAMINGO_WEBHOOK_SECRET is not set")

    raw_body = await request.body()
    if not verify_klamingo_signature(
        raw_body=raw_body,
        signature_header=x_klamingo_signature,
        secret=secret,
        tolerance_seconds=SIGNATURE_TOLERANCE_SECONDS,
    ):
        raise HTTPException(status_code=401, detail="Invalid Klamingo webhook signature")

    payload: dict[str, Any] = await request.json()
    event_data: dict[str, Any] = payload.get("event", payload)
    item_codes = tuple(str(code) for code in event_data.get("item_codes", []))
    matched_items = sorted(TARGET_ITEMS.intersection(item_codes))

    if not matched_items:
        return {
            "accepted": True,
            "action": "ignored_non_target_items",
            "item_codes": list(item_codes),
        }

    event_id = str(event_data.get("event_id") or payload.get("event_id") or "")
    delivery_id = x_klamingo_delivery_id or str(payload.get("delivery_id") or event_id)
    accession_key = str(
        event_data.get("prior_8k_accession")
        or event_data.get("accession_number")
        or event_id
    )

    signal = Sec8kSignalEvent(
        event_id=event_id,
        delivery_id=delivery_id,
        ticker=event_data.get("ticker"),
        cik=event_data.get("cik"),
        form_type=str(event_data.get("form_type", "8-K")),
        item_codes=item_codes,
        materiality_tier=str(event_data.get("materiality_tier", "standard")),
        market_session=event_data.get("market_session"),
        is_amendment=bool(event_data.get("is_amendment", False)),
        prior_8k_accession=event_data.get("prior_8k_accession"),
        published_at=event_data.get("published_at"),
        available_at=event_data.get("available_at"),
        evidence_url=event_data.get("evidence_url") or event_data.get("source_url"),
    )

    state = STORE.record(signal, accession_key=accession_key)
    if state != "duplicate_delivery":
        dispatch_to_nautilus_bus(signal, state=state)

    return {
        "accepted": True,
        "state": state,
        "event_id": signal.event_id,
        "matched_items": matched_items,
        "ticker": signal.ticker,
    }
