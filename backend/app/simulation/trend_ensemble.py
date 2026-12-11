"""Donchian ensemble trend following. Rules: docs/research/TREND_ENSEMBLE_PROTOCOL.md."""
import numpy as np
import pandas as pd

LOOKBACKS = (5, 10, 20, 30, 60, 90, 150, 250, 360)
VOL_TARGET = 0.25
VOL_DAYS = 90
COST = 0.0016


def _model(close: np.ndarray, upper: np.ndarray, mid: np.ndarray) -> np.ndarray:
    """One lookback: 1.0 while long. Enter at the channel high, exit at the rising midpoint stop."""
    out = np.zeros(len(close))
    long, stop = False, 0.0
    for i, price in enumerate(close):
        if np.isnan(upper[i]):
            continue
        if long:
            if price <= stop:
                long = False
            else:
                stop = max(stop, mid[i])
        elif price >= upper[i]:
            long, stop = True, mid[i]
        out[i] = 1.0 if long else 0.0
    return out


def signal(close: pd.Series) -> pd.Series:
    """Fraction of lookback models that are long at each close."""
    models = []
    for n in LOOKBACKS:
        high, low = close.rolling(n).max(), close.rolling(n).min()
        models.append(_model(close.to_numpy(), high.to_numpy(), ((high + low) / 2).to_numpy()))
    return pd.Series(np.mean(models, axis=0), index=close.index)


def weights(closes: pd.DataFrame) -> pd.DataFrame:
    """Target weight per coin, decided with data up to and including each close."""
    out = {}
    for coin in closes:
        c = closes[coin].dropna()
        vol = c.pct_change(fill_method=None).rolling(VOL_DAYS).std() * np.sqrt(365)
        w = signal(c) * (VOL_TARGET / vol).clip(upper=1.0)
        w[np.arange(len(c)) < max(LOOKBACKS) - 1] = 0.0
        out[coin] = w
    return pd.DataFrame(out).reindex(closes.index).fillna(0.0) / closes.shape[1]


def portfolio_returns(closes: pd.DataFrame, cost: float = COST) -> pd.Series:
    """Daily net returns: yesterday's weights earn today's move, minus cost of changing them."""
    held = weights(closes).shift(1).fillna(0.0)
    gross = (held * closes.pct_change(fill_method=None).fillna(0.0)).sum(axis=1)
    turnover = held.diff().abs().sum(axis=1).fillna(0.0)
    return gross - cost * turnover
