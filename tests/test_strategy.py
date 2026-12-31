import pandas as pd

from neptune.research import holdout, strategy
from neptune.research.ridge import walk_forward
from neptune.research.universe import tradable
from tests.factories import panel


def test_ridge_predictions_do_not_change_when_future_arrives():
    p = panel(days=200)
    cut = p.index[170]
    q = p.until(cut)
    names = ["momentum_7d", "reversal_1d"]
    full = walk_forward(p, tradable(p), names).loc[: p.index[165]]
    past = walk_forward(q, tradable(q), names).loc[: p.index[165]]
    pd.testing.assert_frame_equal(full, past, check_freq=False)
    assert full.notna().any().any()


def test_blend_spec_end_to_end():
    p = panel()
    res = strategy.evaluate(p, strategy.Spec(signals={"momentum_7d": 1, "reversal_1d": 1}))
    assert res.weights.abs().sum(axis=1).max() <= 2 + 1e-9
    assert res.turnover.sum() > 0


def test_verdict_fails_a_losing_series():
    idx = pd.date_range("2025-01-01", periods=300, freq="D", tz="UTC")
    r = pd.Series(-0.001, index=idx)
    assert holdout.verdict(r, r, 24)["passed"] is False


def test_shaped_weights_stay_neutral_and_causal():
    p = panel()
    spec = strategy.Spec(signals={"carry_7d": 1, "momentum_30d": 1}, beta_neutral=True, inverse_vol=True)
    w = strategy.raw_weights(p, spec)
    assert w.sum(axis=1).abs().max() < 0.05
    assert (w.abs().sum(axis=1) <= 1 + 1e-9).all()
    cut = p.index[100]
    pd.testing.assert_frame_equal(w.loc[:cut], strategy.raw_weights(p.until(cut), spec), check_freq=False)
