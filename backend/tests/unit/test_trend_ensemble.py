import numpy as np
import pandas as pd

from app.simulation.trend_ensemble import portfolio_returns, signal


def series(values):
    return pd.Series(values, index=pd.date_range("2020-01-01", periods=len(values), tz="UTC"), dtype=float)


def test_signal_is_long_in_uptrend_and_flat_after_crash():
    up = series(np.linspace(100, 300, 400))
    assert signal(up).iloc[-1] == 1.0
    crashed = series(list(np.linspace(100, 300, 400)) + [10.0])
    assert signal(crashed).iloc[-1] == 0.0


def test_future_prices_do_not_change_past_returns():
    rng = np.random.default_rng(1)
    closes = pd.DataFrame({"A": series(100 * np.exp(np.cumsum(rng.normal(0, 0.03, 600))))})
    changed = closes.copy()
    changed.iloc[500:] *= 3
    a, b = portfolio_returns(closes), portfolio_returns(changed)
    pd.testing.assert_series_equal(a.iloc[:500], b.iloc[:500])


def test_costs_reduce_returns():
    rng = np.random.default_rng(2)
    closes = pd.DataFrame({"A": series(100 * np.exp(np.cumsum(rng.normal(0.002, 0.03, 600))))})
    assert portfolio_returns(closes, cost=0.0016).sum() < portfolio_returns(closes, cost=0.0).sum()
