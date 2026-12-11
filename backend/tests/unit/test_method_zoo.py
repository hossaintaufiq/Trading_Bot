import numpy as np
import pandas as pd
import pytest

from app.simulation.method_zoo import carry_returns, net_returns, strategies


def prices(seed=3, days=600, coins=5):
    rng = np.random.default_rng(seed)
    index = pd.date_range("2020-01-01", periods=days, tz="UTC")
    return pd.DataFrame(100 * np.exp(np.cumsum(rng.normal(0, 0.03, (days, coins)), axis=0)),
                        index=index, columns=list("ABCDE")[:coins])


@pytest.mark.parametrize("name", list(strategies()))
def test_no_strategy_sees_the_future(name):
    closes = prices()
    changed = closes.copy()
    changed.iloc[500:] *= 3
    build = strategies()[name]
    pd.testing.assert_series_equal(net_returns(closes, build).iloc[:500], net_returns(changed, build).iloc[:500])


@pytest.mark.parametrize("name", list(strategies()))
def test_no_strategy_uses_leverage(name):
    assert strategies()[name](prices()).sum(axis=1).max() <= 1.0 + 1e-9


def test_carry_collects_funding_after_paying_entry_cost():
    funding = pd.DataFrame({"A": [0.001] * 30}, index=pd.date_range("2020-01-01", periods=30, tz="UTC"))
    r = carry_returns(funding, filtered=False, cost=0.003, capital=1.5)
    assert r.iloc[0] == 0.0
    assert r.iloc[1] == pytest.approx((0.001 - 0.003) / 1.5)
    assert r.iloc[2] == pytest.approx(0.001 / 1.5)


def test_filtered_carry_stays_out_when_funding_is_negative():
    funding = pd.DataFrame({"A": [-0.001] * 30}, index=pd.date_range("2020-01-01", periods=30, tz="UTC"))
    assert carry_returns(funding).abs().sum() == 0.0
