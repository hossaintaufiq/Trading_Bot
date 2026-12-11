"""Paper day trader: only trades from the forward start, marks unfinished trades as open."""
import numpy as np
import pandas as pd

from app.simulation.paper_day_trader import build_snapshot


def trending_frame(days: int = 40, last_day_hours: int = 12) -> pd.DataFrame:
    """Quiet uptrend, then a modest rally (below the 3R target) on the last, unfinished day."""
    n = (days - 1) * 24 + last_day_hours
    close = 100 + np.arange(n) * 0.01
    close[-last_day_hours:] += np.linspace(0, 1.2, last_day_hours)
    open_ = np.concatenate([[100.0], close[:-1]])
    return pd.DataFrame({
        "timestamp": pd.date_range("2026-11-02", periods=n, freq="h", tz="UTC"),
        "open": open_, "high": np.maximum(open_, close) + 0.05, "low": np.minimum(open_, close) - 0.05,
        "close": close, "volume": np.full(n, 50.0),
    })


def snapshot(start_offset_days: int = 0):
    df = trending_frame()
    last = df["timestamp"].iloc[-1]
    start = last.floor("D") - pd.Timedelta(days=start_offset_days)
    return build_snapshot({"BTCUSDT": df}, last + pd.Timedelta(hours=1), start)


def test_unfinished_trade_is_reported_open():
    s = snapshot()
    assert s["open_trades"] == 1 and s["closed_trades"] == 0
    assert s["trades"][0]["exit_time"] is None
    assert s["watchlist"][0]["status"] == "signalled_today"
    assert not s["stale"]


def test_nothing_is_traded_before_forward_start():
    s = snapshot(start_offset_days=-1)
    assert s["trades"] == [] and s["equity"] == s["initial"]


def test_always_labelled_paper_and_not_validated():
    s = snapshot()
    assert s["paper_only"] is True
    assert s["backtest"]["passed"] is False
