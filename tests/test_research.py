import numpy as np
import pandas as pd
import pytest

from neptune.research import backtest, portfolio, signals, stats
from neptune.research.universe import tradable
from tests.factories import panel


@pytest.fixture(scope="module")
def p():
    return panel()


@pytest.mark.parametrize("name", list(signals.CANDIDATES))
def test_no_signal_looks_ahead(p, name):
    cut = p.index[100]
    full = signals.CANDIDATES[name](p).loc[:cut]
    past = signals.CANDIDATES[name](p.until(cut))
    pd.testing.assert_frame_equal(full, past, check_freq=False, check_like=True)


def test_universe_is_point_in_time(p):
    cut = p.index[80]
    pd.testing.assert_frame_equal(tradable(p, 10).loc[:cut], tradable(p.until(cut), 10), check_freq=False)
    assert tradable(p, 10).sum(axis=1).max() == 10


def test_weights_are_neutral_with_unit_gross(p):
    w = portfolio.neutral_weights(signals.momentum(7)(p), tradable(p))
    live = w[w.abs().sum(axis=1) > 0]
    assert len(live) > 0
    assert np.allclose(live.sum(axis=1), 0, atol=1e-9)
    assert (live.abs().sum(axis=1) <= 1 + 1e-9).all()
    assert live.abs().max().max() <= portfolio.MAX_WEIGHT + 1e-12


def test_backtest_charges_costs_and_funding():
    idx = pd.date_range("2023-01-01", periods=2, freq="D", tz="UTC")
    w = pd.DataFrame({"A": [1.0, 1.0]}, index=idx)
    fwd = pd.DataFrame({"A": [0.10, 0.0]}, index=idx)
    fund = pd.DataFrame({"A": [0.01, 0.0]}, index=idx)
    res = backtest.run(w, fwd, fund, cost=0.001)
    assert res.net.iloc[0] == pytest.approx(0.10 - 0.01 - 0.001)
    drifted = 1.10 / (1 + res.net.iloc[0])
    assert res.turnover.iloc[1] == pytest.approx(abs(1 - drifted))


def test_vol_target_ignores_the_future(p):
    mask = tradable(p)
    w = portfolio.neutral_weights(signals.momentum(7)(p), mask)
    fwd = p.forward_returns()
    cut = p.index[90]
    q = p.until(cut)
    full = backtest.vol_target(w, fwd, p.funding).loc[:cut]
    past = backtest.vol_target(w.loc[:cut], q.forward_returns(), q.funding)
    pd.testing.assert_frame_equal(full, past, check_freq=False)


def test_drawdown_and_bootstrap():
    r = pd.Series([0.1, -0.5, 0.1])
    assert stats.max_drawdown(r) == pytest.approx(0.5)
    good = pd.Series(np.random.default_rng(1).normal(0.01, 0.01, 400))
    assert stats.bootstrap_positive(good, samples=500) > 0.99
