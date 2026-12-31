import pandas as pd
import pytest

from neptune.data.bars import funding_between_fills, funding_known_at, to_bars
from neptune.data.panel import build_panel
from tests.factories import funding, hourly


def test_bar_uses_only_hours_closed_by_decision_time():
    h = hourly(72, 1)
    bars = to_bars(h)
    t = pd.Timestamp("2023-01-02", tz="UTC")
    assert bars.loc[t, "close"] == h["close"].iloc[23]  # the 23:00 bar, closing at 00:00
    assert bars.loc[t, "fill"] == h["close"].iloc[24]  # the 00:00 bar, closing at 01:00


def test_funding_is_assigned_between_fills():
    idx = pd.date_range("2023-01-01", periods=4, freq="24h", tz="UTC")
    stamps = pd.DataFrame({"time": pd.to_datetime(["2023-01-02 00:00:00.004", "2023-01-02 08:00:00.000"], utc=True),
                           "rate": [0.01, 0.02]})
    out = funding_between_fills(stamps, idx)
    assert out.iloc[0] == pytest.approx(0.01)  # 00:00 settles before the 01:00 fill on Jan 2
    assert out.iloc[1] == pytest.approx(0.02)


def test_delisted_contract_keeps_its_final_fall():
    a, b = hourly(240, 1), hourly(240, 2).iloc[:126].copy()
    b.loc[b.index[-5:], "close"] = 1.0
    p = build_panel({"A": (a, funding(10)), "B": (b, funding(10))})
    fwd = p.forward_returns()["B"].dropna()
    assert fwd.iloc[-1] < -0.9


def test_signal_funding_stops_at_the_decision_time():
    idx = pd.date_range("2023-01-01", periods=3, freq="24h", tz="UTC")
    stamps = pd.DataFrame({"time": pd.to_datetime(["2023-01-02 00:00", "2023-01-02 01:00"], utc=True),
                           "rate": [0.01, 0.05]})
    known = funding_known_at(stamps, idx)
    assert known.iloc[1] == pytest.approx(0.01)  # the 01:00 settlement is not known at 00:00
    assert known.iloc[2] == pytest.approx(0.05)
