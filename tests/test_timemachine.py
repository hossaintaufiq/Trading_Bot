from datetime import datetime, timezone
from decimal import Decimal

import numpy as np
import pytest
from fastapi.testclient import TestClient

from neptune.api import app as api
from neptune.execution.paper import Fill
from neptune.live.decisions import decisions
from neptune.live.store import Store
from neptune.research.timemachine import simulate, trade_report

CLOSES = 100 * np.exp(np.cumsum(np.random.default_rng(3).normal(0.001, 0.01, 2000)))


def test_ten_thousand_paths_start_at_now_without_inherited_trend():
    paths = simulate(CLOSES, 24)
    assert paths.shape == (10_000, 25)
    assert np.all(paths[:, 0] == 1)
    assert abs(np.log(paths[:, -1]).mean()) < 0.003  # the past 0.1%/h uptrend is removed
    with pytest.raises(ValueError):
        simulate(CLOSES[:50], 24)


def test_long_and_short_reports_mirror_each_other_and_pay_costs():
    long, short = (trade_report(CLOSES, s, 24, 100) for s in ("long", "short"))
    assert sum(long["histogram"]["counts"]) == 10_000
    assert long["average"] + short["average"] == pytest.approx(-0.4, abs=0.05)  # two round trips
    assert long["worst_5pct"] < 0 < long["best_5pct"]


def test_decisions_label_buy_sell_and_hold():
    store = Store(":memory:")
    old, now = datetime(2026, 1, 1, tzinfo=timezone.utc), datetime(2026, 1, 2, tzinfo=timezone.utc)
    store.record_fill(old, Fill("HELDUSDT", Decimal(1), Decimal(10), Decimal(0)))
    store.record_fill(now, Fill("NEWUSDT", Decimal(2), Decimal(10), Decimal(0)))
    store.record_fill(now, Fill("SHORTUSDT", Decimal(-1), Decimal(10), Decimal(0)))
    store.record_cycle(now, False, [], {"HELDUSDT": 0.02, "NEWUSDT": 0.03, "SHORTUSDT": -0.01})
    rows = {r["symbol"]: r for r in decisions(store)["rows"]}
    assert [rows[s]["action"] for s in ("HELDUSDT", "NEWUSDT", "SHORTUSDT")] == ["HOLD", "BUY", "SELL"]
    assert rows["SHORTUSDT"]["position"] == "short"


def test_time_machine_endpoint_validates_input(monkeypatch):
    monkeypatch.setattr(api, "recent_closes", lambda symbol: CLOSES)
    client = TestClient(api.app)
    assert client.get("/api/timemachine?symbol=BTCUSDT").json()["paths"] == 10_000
    assert client.get("/api/timemachine?symbol=../etc").status_code == 422
    assert client.get("/api/timemachine?symbol=BTCUSDT&hours=999").status_code == 422


def test_hourly_checks_and_small_rebalances_keep_the_days_actions():
    store = Store(":memory:")
    morning = datetime(2026, 1, 2, 1, tzinfo=timezone.utc)
    store.record_fill(morning, Fill("NEWUSDT", Decimal(2), Decimal(10), Decimal(0)))
    store.record_cycle(morning, False, [], {"NEWUSDT": 0.03})
    store.record_cycle(morning.replace(hour=5), False, [], {"NEWUSDT": 0.03})
    store.record_cycle(morning.replace(hour=6), False, [], {})
    out = decisions(store)
    assert out["time"].startswith("2026-01-02T05") and out["rows"][0]["action"] == "BUY"


def test_a_wanted_but_untraded_contract_is_not_called_holding():
    store = Store(":memory:")
    store.record_cycle(datetime(2026, 1, 2, tzinfo=timezone.utc), False, [], {"BTCUSDT": 0.01})
    assert decisions(store)["rows"][0]["action"] == "SKIP"
