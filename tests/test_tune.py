import numpy as np
import pandas as pd

from neptune.research import btc_long, ml
from neptune.research.tune import smooth
from neptune.research.universe import tradable
from tests.factories import panel


def test_model_predictions_ignore_the_future():
    p = panel(days=300)
    end = p.index[280]
    q = p.until(end)
    full = ml.walk_forward(p, tradable(p), "gbm").loc[: p.index[269]]
    past = ml.walk_forward(q, tradable(q), "gbm").loc[: p.index[269]]
    pd.testing.assert_frame_equal(full, past, check_freq=False)


def test_smoothing_and_btc_rules_are_causal():
    w = pd.DataFrame(np.random.default_rng(1).normal(0, 0.02, (30, 4)))
    pd.testing.assert_frame_equal(smooth(w, 3).iloc[:20], smooth(w.iloc[:20], 3))
    idx = pd.date_range("2010-07-01", periods=900, freq="D", tz="UTC")
    price = pd.Series(np.exp(np.cumsum(np.random.default_rng(2).normal(0, 0.03, 900))), index=idx)
    full, _ = btc_long.walk_forward(price)
    past, _ = btc_long.walk_forward(price.iloc[:700])
    pd.testing.assert_series_equal(full.loc[past.index], past)
