import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import httpx

from neptune.__main__ import next_wake
from neptune.execution.binance import BinanceBroker
from neptune.execution.orders import Order
from neptune.live import gate
from neptune.live.store import Store

NOW = datetime(2026, 1, 1, 1, 5, tzinfo=timezone.utc)


def paper_store(days, step):
    store = Store(":memory:")
    for i in range(days + 1):
        store.record_equity(NOW + timedelta(days=i), Decimal(1000) + i * step + (i % 3))
    return store


def test_gate_blocks_by_default_and_opens_only_when_all_hold(tmp_path):
    assert len(gate.blockers(Store(":memory:"), tmp_path, {})) == 3
    (tmp_path / "holdout.json").write_text(json.dumps({"passed": True}))
    env = {gate.ENABLE_VAR: gate.ENABLE_VALUE}
    assert gate.blockers(paper_store(61, 2), tmp_path, env) == []
    assert gate.blockers(paper_store(61, -2), tmp_path, env)
    assert gate.blockers(paper_store(30, 2), tmp_path, env)


def test_order_request_is_signed_and_idempotent():
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, json={"executedQty": "2", "avgPrice": "10"})

    client = httpx.Client(base_url="https://x", transport=httpx.MockTransport(handler))
    store = Store(":memory:")
    broker = BinanceBroker("k", "s", store, client=client)
    broker.place(Order("AUSDT", Decimal(-2), Decimal(10), reduce_only=True), NOW)
    url = str(seen[-1].url)
    assert "signature=" in url and "side=SELL" in url and "reduceOnly=true" in url
    assert "newClientOrderId=nep-2026010101-AUSDT" in url
    assert store.fills()[0]["quantity"] == "-2"


def test_next_wake_marks_the_daily_rebalance():
    t, rebalance = next_wake(datetime(2026, 1, 1, 0, 30, tzinfo=timezone.utc), 24)
    assert t.hour == 1 and rebalance
    t, rebalance = next_wake(t, 24)
    assert t.hour == 2 and not rebalance


def test_funding_history_is_paged():
    from neptune.live.market import Market

    def handler(request):
        since = int(request.url.params["startTime"])
        n = 1000 if since < 1000 else 5
        return httpx.Response(200, json=[{"fundingTime": since + i, "fundingRate": "0.1"} for i in range(n)])

    market = Market(httpx.Client(base_url="https://x", transport=httpx.MockTransport(handler)))
    assert len(market.funding("AUSDT", datetime(1970, 1, 1, tzinfo=timezone.utc))) == 1005
