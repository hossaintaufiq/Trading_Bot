"""Performance statistics."""
import numpy as np
import pandas as pd


def sharpe(r: pd.Series, hours: int = 24) -> float:
    r = r.dropna()
    if len(r) < 2 or r.std() == 0:
        return 0.0
    return float(r.mean() / r.std() * np.sqrt(365 * 24 / hours))


def total_return(r: pd.Series) -> float:
    return float((1 + r.fillna(0)).prod() - 1)


def max_drawdown(r: pd.Series) -> float:
    equity = (1 + r.fillna(0)).cumprod()
    peak = equity.cummax().clip(lower=1.0)
    return float((1 - equity / peak).max())


def bootstrap_positive(r: pd.Series, block: int = 20, samples: int = 5000, seed: int = 7) -> float:
    """Circular block bootstrap: share of resamples with a positive mean."""
    x = r.dropna().to_numpy()
    if len(x) < block:
        return 0.0
    rng = np.random.default_rng(seed)
    k = int(np.ceil(len(x) / block))
    starts = rng.integers(0, len(x), size=(samples, k))
    idx = (starts[:, :, None] + np.arange(block)).reshape(samples, -1)[:, : len(x)] % len(x)
    return float((x[idx].mean(axis=1) > 0).mean())


def summary(r: pd.Series, hours: int = 24) -> dict:
    per_year = 365 * 24 / hours
    years = len(r) / per_year
    total = total_return(r)
    cagr = (1 + total) ** (1 / years) - 1 if years > 0 and total > -1 else -1.0
    return {
        "return": total,
        "cagr": cagr,
        "vol": float(r.std() * np.sqrt(per_year)),
        "sharpe": sharpe(r, hours),
        "max_drawdown": max_drawdown(r),
        "by_year": {int(y): total_return(g) for y, g in r.groupby(r.index.year)},
    }
