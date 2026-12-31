"""Walk-forward machine-learned rankers. Each prediction uses earlier outcomes only."""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.neural_network import MLPRegressor

from neptune.data.panel import Panel
from neptune.research import signals
from neptune.research.ridge import _rank

REFIT_DAYS = 90
MIN_TRAIN_DAYS = 180

MODELS = {
    "gbm": lambda: HistGradientBoostingRegressor(max_depth=3, learning_rate=0.03, max_iter=150,
                                                 min_samples_leaf=500, random_state=7),
    "mlp": lambda: MLPRegressor(hidden_layer_sizes=(16, 8), alpha=0.01, batch_size=512,
                                max_iter=60, early_stopping=True, random_state=7),
}


def walk_forward(p: Panel, mask: pd.DataFrame, kind: str) -> pd.DataFrame:
    x = np.stack([_rank(f(p), mask).to_numpy() for f in signals.CANDIDATES.values()], axis=2)
    y = _rank(p.forward_returns(), mask).to_numpy()
    m = mask.to_numpy()
    pred = np.full(y.shape, np.nan)
    per_day = 24 // p.hours
    step, first = REFIT_DAYS * per_day, MIN_TRAIN_DAYS * per_day
    for start in range(first, len(y), step):
        rows = m[: start - 2]  # the last two outcomes are not yet known
        if rows.sum() < 1000:
            continue
        model = MODELS[kind]().fit(x[: start - 2][rows], y[: start - 2][rows])
        block, live = x[start : start + step], m[start : start + step]
        out = np.full(live.shape, np.nan)
        if live.any():
            out[live] = model.predict(block[live])
        pred[start : start + step] = out
    return pd.DataFrame(pred, index=p.index, columns=p.close.columns)
