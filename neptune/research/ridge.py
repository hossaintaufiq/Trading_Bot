"""Walk-forward ridge regression on cross-sectional signal ranks."""
import numpy as np
import pandas as pd

from neptune.data.panel import Panel
from neptune.research import signals

REFIT_DAYS = 30
MIN_TRAIN_DAYS = 120
PENALTY = 0.1  # relative to the number of training rows


def _rank(x: pd.DataFrame, mask: pd.DataFrame) -> pd.DataFrame:
    """Cross-sectional ranks mapped to (-0.5, 0.5); missing values are neutral."""
    r = x.where(mask).replace([np.inf, -np.inf], np.nan).rank(axis=1, pct=True)
    return (r - 0.5).fillna(0.0)


def walk_forward(p: Panel, mask: pd.DataFrame, names: list[str] | None = None) -> pd.DataFrame:
    """Predicted relative return for each (time, symbol), using only earlier outcomes."""
    names = names or list(signals.CANDIDATES)
    per_day = 24 // p.hours
    x = np.stack([_rank(signals.CANDIDATES[n](p), mask).to_numpy() for n in names], axis=2)
    y = _rank(p.forward_returns(), mask).to_numpy()
    m = mask.to_numpy()
    pred = np.full(y.shape, np.nan)
    step, first, k = REFIT_DAYS * per_day, MIN_TRAIN_DAYS * per_day, len(names)
    for start in range(first, len(y), step):
        # Outcome t is known at fill t+1, so stop two bars before the refit point.
        rows = m[: start - 2]
        a, b = x[: start - 2][rows], y[: start - 2][rows]
        if len(b) < 10 * k:
            continue
        coef = np.linalg.solve(a.T @ a + PENALTY * len(b) * np.eye(k) / 12, a.T @ b)
        pred[start : start + step] = x[start : start + step] @ coef
    return pd.DataFrame(pred, index=p.index, columns=p.close.columns)
