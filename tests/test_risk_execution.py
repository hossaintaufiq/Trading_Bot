from datetime import datetime, timedelta, timezone
from decimal import Decimal as D

from neptune.execution.orders import Filters, Order, plan
from neptune.execution.paper import PaperAccount
from neptune.risk.limits import check

NOW = datetime(2026, 1, 2, tzinfo=timezone.utc)


def decide(target, equity=1000.0, peak=1000.0, day=1000.0, age=0):
    return check(target, equity, peak, day, NOW - timedelta(hours=age), NOW)


def test_drawdown_daily_loss_and_stale_data_halt():
    assert decide({"A": 0.05}, equity=840).flatten
    assert decide({"A": 0.05}, equity=950, day=1000).halted
    stale = decide({"A": 0.05}, age=4)
    assert stale.halted and not stale.flatten
    assert not decide({"A": 0.05, "B": -0.05}).halted


def test_name_gross_and_net_limits():
    w = decide({"A": 0.5, "B": -0.05}).weights
    assert w["A"] <= 0.10 + 1e-9
    big = {f"S{i}": (0.1 if i % 2 else -0.1) for i in range(40)}
    assert sum(abs(v) for v in decide(big).weights.values()) <= 2 + 1e-9
    lopsided = {f"S{i}": 0.09 for i in range(5)}
    assert sum(decide(lopsided).weights.values()) <= 0.10 + 1e-9


def test_plan_rounds_skips_dust_and_closes_fully():
    orders = plan({"A": 0.1, "B": 0.001}, D(1000), {"C": D("0.5")},
                  {"A": D(3), "B": D(10), "C": D(2)}, {"C": Filters(step=D(1))})
    by = {o.symbol: o for o in orders}
    assert by["A"].quantity == D("33.333")
    assert "B" not in by  # below minimum notional
    assert by["C"].quantity == D("-0.5") and by["C"].reduce_only
    assert orders[0].symbol == "C"


def test_paper_account_round_trip_and_funding():
    acct = PaperAccount(D(1000))
    acct.fill(Order("A", D(10), D(100)))
    assert acct.equity({"A": D(100)}) < D(1000)  # fees and slippage
    acct.pay_funding("A", D("0.001"), D(100))
    acct.fill(Order("A", D(-15), D(110)))
    assert acct.positions["A"] == D(-5)
    assert acct.entry["A"] == D(110) * D("0.9995")
    acct.fill(Order("A", D(5), D(110)))
    assert not acct.positions
    assert D(1090) < acct.cash < D(1100)
