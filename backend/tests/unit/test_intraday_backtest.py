"""Day-trading engine: no look-ahead, honest fills, costs applied, RiskManager enforced."""
from decimal import Decimal

import numpy as np
import pandas as pd
import pytest

from app.simulation.intraday_backtest import FEE, Candidate, candidates_for, run_portfolio, stats
from app.strategies.intraday import Features, Rule, all_rules, find_setups


def make_df(days: int = 60, seed: int = 3) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    n = days * 24
    close = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, n)))
    open_ = np.concatenate([[100.0], close[:-1]])
    return pd.DataFrame({
        "timestamp": pd.date_range("2024-01-01", periods=n, freq="h", tz="UTC"),
        "open": open_, "high": np.maximum(open_, close) * 1.004, "low": np.minimum(open_, close) * 0.996,
        "close": close, "volume": rng.uniform(10, 100, n),
    })


def test_there_are_54_preregistered_rules():
    assert len({r.name for r in all_rules()}) == 54


@pytest.mark.parametrize("family", ["breakout", "momentum", "reversion", "channel"])
def test_setups_do_not_depend_on_future_bars(family):
    df = make_df()
    cut = 900
    for rule in [r for r in all_rules() if r.family == family]:
        full = [s for s in find_setups(Features(df), rule) if s.idx < cut]
        truncated = find_setups(Features(df.iloc[:cut]), rule)
        assert full == truncated, rule.name


def test_fill_is_next_open_and_exit_same_day():
    df = make_df()
    rule = Rule("breakout", {"k": 0.3, "trend": 0, "stop": 0.5}, 3.0)
    cands = candidates_for("BTCUSDT", Features(df), rule)
    assert cands
    by_time = df.set_index("timestamp")
    for c in cands:
        assert c.fill_time == c.signal_time + pd.Timedelta(hours=1)
        assert c.raw_entry == by_time.loc[c.fill_time, "open"]
        assert c.exit_time.date() == c.fill_time.date()


def cand(symbol="BTCUSDT", raw_exit=103.0, hour=1):
    t = pd.Timestamp("2024-01-02", tz="UTC") + pd.Timedelta(hours=hour)
    return Candidate(symbol, t - pd.Timedelta(hours=1), t, t + pd.Timedelta(hours=5), 100.0, 98.0, 106.0,
                     100.0, raw_exit, "day_end")


def test_costs_are_charged_on_both_sides():
    res = run_portfolio([cand(raw_exit=100.0)], "r")
    t = res.trades[0]
    assert t.gross_pnl == 0
    assert t.fees == t.qty * (t.entry_price + t.exit_price) * FEE
    assert t.net_pnl < 0
    assert res.final == Decimal("1000") + t.net_pnl


def test_every_trade_has_a_risk_manager_token_and_small_risk():
    res = run_portfolio([cand()], "r")
    t = res.trades[0]
    assert t.risk_token.startswith("rat_v1_")
    assert t.qty * Decimal("2") <= Decimal("1000") * Decimal("0.005") + Decimal("0.001")


def test_max_two_open_positions():
    res = run_portfolio([cand("AAA"), cand("BBB"), cand("CCC")], "r")
    assert len(res.trades) == 2
    assert res.rejections == {"MAX_POSITIONS_REACHED": 1}


def test_stats_on_empty_result():
    assert stats(run_portfolio([], "r"))["trades"] == 0
