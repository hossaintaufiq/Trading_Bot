from datetime import datetime, timezone
from decimal import Decimal

from neptune.execution.broker import PaperBroker
from neptune.live.runner import Runner
from neptune.live.store import Store
from neptune.research.strategy import Spec
from tests.factories import funding, panel

NOW = datetime(2023, 5, 1, 1, 5, tzinfo=timezone.utc)


class FakeMarket:
    def __init__(self):
        self.data = panel()

    def prices(self):
        return {s: Decimal("100") for s in self.data.close.columns}

    def filters(self):
        return {}

    def liquid_symbols(self, allowed, limit=150):
        return list(self.data.close.columns)

    def panel(self, symbols, days, hours=24, now=None):
        return self.data

    def funding(self, symbol, start):
        return funding(0)


def runner(store):
    market = FakeMarket()
    spec = Spec(signals={"momentum_7d": 1})
    return Runner(market, PaperBroker(store, market), store, spec)


def test_cycle_opens_positions_and_survives_restart():
    store = Store(":memory:")
    out = runner(store).cycle(NOW)
    assert not out["halted"] and out["orders"] > 10
    again = runner(store)
    assert again.broker.positions() and len(store.fills()) == out["orders"]


def test_drawdown_flattens_and_latches():
    store = Store(":memory:")
    runner(store).cycle(NOW)
    store.record_equity(datetime(2023, 4, 30, tzinfo=timezone.utc), Decimal(5000))
    out = runner(store).cycle(NOW)
    assert out["halted"] and not runner(store).broker.positions()
    assert store.get("halt")
    assert runner(store).cycle(NOW)["halted"]


def test_midday_run_is_not_stale_but_a_missing_day_is():
    assert not runner(Store(":memory:")).cycle(NOW.replace(hour=15))["halted"]
    late = runner(Store(":memory:")).cycle(NOW.replace(day=2, hour=15))
    assert late["halted"] and late["orders"] == 0


def test_record_starts_at_the_opening_balance():
    store = Store(":memory:")
    runner(store).cycle(NOW)
    curve = store.equity_curve()
    assert curve[0][1] == Decimal(1000) and curve[-1][1] < curve[0][1]
