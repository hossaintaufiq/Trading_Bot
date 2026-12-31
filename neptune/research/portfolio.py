"""Turn a signal into dollar-neutral target weights."""
import numpy as np
import pandas as pd

MAX_WEIGHT = 0.05
MIN_NAMES = 20


def neutral_weights(signal: pd.DataFrame, mask: pd.DataFrame, max_weight: float = MAX_WEIGHT) -> pd.DataFrame:
    """Cross-sectional ranks, demeaned, gross 1.0. Flat when too few names exist."""
    s = signal.where(mask).replace([np.inf, -np.inf], np.nan)
    ranks = s.rank(axis=1)
    centred = ranks.sub(ranks.mean(axis=1), axis=0)
    w = centred.div(centred.abs().sum(axis=1).replace(0, np.nan), axis=0)
    w = w.clip(-max_weight, max_weight)
    w = w.where(s.notna().sum(axis=1) >= MIN_NAMES, np.nan)
    return w.fillna(0.0)


def blend(weight_sets: list[pd.DataFrame], max_weight: float = MAX_WEIGHT) -> pd.DataFrame:
    """Equal-weight average, rescaled back to gross 1.0 so diversification is not lost as cash."""
    total = sum(weight_sets) / len(weight_sets)
    gross = total.abs().sum(axis=1)
    return total.div(gross.where(gross > 0), axis=0).clip(-max_weight, max_weight).fillna(0.0)
