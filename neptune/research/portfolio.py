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


def _renormalise(w: pd.DataFrame, max_weight: float) -> pd.DataFrame:
    gross = w.abs().sum(axis=1)
    return w.div(gross.where(gross > 0), axis=0).clip(-max_weight, max_weight).fillna(0.0)


def inverse_vol(weights: pd.DataFrame, returns: pd.DataFrame, window: int,
                max_weight: float = MAX_WEIGHT) -> pd.DataFrame:
    """Give volatile names less capital, keeping long and short sides equal."""
    held = weights != 0
    vol = returns.rolling(window, min_periods=window // 2).std().where(held)
    vol = vol.clip(lower=vol.quantile(0.1, axis=1), axis=0)  # no near-zero divisors
    scaled = (weights / vol).where(held).fillna(0.0)
    longs, shorts = scaled.clip(lower=0), scaled.clip(upper=0)
    w = 0.5 * (longs.div(longs.sum(axis=1).replace(0, np.nan), axis=0)
               - shorts.div(shorts.sum(axis=1).replace(0, np.nan), axis=0))
    return _renormalise(w.fillna(0.0), max_weight)


def beta_neutral(weights: pd.DataFrame, returns: pd.DataFrame, mask: pd.DataFrame, window: int,
                 max_weight: float = MAX_WEIGHT) -> pd.DataFrame:
    """Remove exposure to the equal-weight market while staying dollar neutral."""
    market = returns.where(mask).mean(axis=1)
    beta = returns.rolling(window, min_periods=window // 2).cov(market)
    beta = beta.div(market.rolling(window, min_periods=window // 2).var(), axis=0)
    held = weights != 0
    b = beta.where(held)
    b = b.sub(b.mean(axis=1), axis=0).fillna(0.0)  # demeaned: subtracting it adds no net position
    w = weights.where(held, 0.0)
    loading = (w * b).sum(axis=1) / (b * b).sum(axis=1).replace(0, np.nan)
    return _renormalise(w - b.mul(loading.fillna(0.0), axis=0), max_weight)
