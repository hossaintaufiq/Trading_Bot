"""Common daily strategies and funding carry. Rules: docs/research/ALL_METHODS_PROTOCOL.md."""
from typing import Callable, Dict

import numpy as np
import pandas as pd

from app.simulation.trend_ensemble import COST, weights

Weights = Callable[[pd.DataFrame], pd.DataFrame]


def _equal(on: pd.DataFrame, closes: pd.DataFrame) -> pd.DataFrame:
    """Each coin gets 1/N of capital while its condition is on."""
    return (on & closes.notna()).astype(float) / closes.shape[1]


def _latched(enter: pd.DataFrame, leave: pd.DataFrame) -> pd.DataFrame:
    """On from an entry day until an exit day."""
    state = pd.DataFrame(np.nan, index=enter.index, columns=enter.columns)
    state = state.mask(enter, 1.0).mask(leave, 0.0)
    return state.ffill().fillna(0.0) > 0


def _sma(n: int) -> Weights:
    return lambda c: _equal(c > c.rolling(n).mean(), c)


def _cross(fast: int, slow: int) -> Weights:
    return lambda c: _equal(c.rolling(fast).mean() > c.rolling(slow).mean(), c)


def _macd(c: pd.DataFrame) -> pd.DataFrame:
    line = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
    return _equal(line > line.ewm(span=9, adjust=False).mean(), c)


def _momentum(n: int) -> Weights:
    return lambda c: _equal(c > c.shift(n), c)


def _breakout(n: int) -> Weights:
    return lambda c: _equal(_latched(c >= c.rolling(n).max(), c <= c.rolling(n // 2).min()), c)


def _rsi(n: int, buy: float, sell: float) -> Weights:
    def run(c: pd.DataFrame) -> pd.DataFrame:
        change = c.diff()
        up = change.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
        down = (-change.clip(upper=0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
        rsi = 100 * up / (up + down)
        return _equal(_latched(rsi < buy, rsi > sell), c)
    return run


def _bollinger(c: pd.DataFrame) -> pd.DataFrame:
    mid, std = c.rolling(20).mean(), c.rolling(20).std()
    return _equal(_latched(c < mid - 2 * std, c > mid), c)


def _ranked(n: int, strongest: bool) -> Weights:
    """Weekly: hold 3 coins ranked by n-day return (strongest must also be rising)."""
    def run(c: pd.DataFrame) -> pd.DataFrame:
        ret = c / c.shift(n) - 1
        pick = ret.rank(axis=1, ascending=not strongest) <= 3
        if strongest:
            pick &= ret > 0
        w = pick.astype(float) / 3
        mondays = pd.Series(w.index.dayofweek == 0, index=w.index)
        return w.where(mondays, axis=0).ffill().fillna(0.0)
    return run


def strategies() -> Dict[str, Weights]:
    out: Dict[str, Weights] = {"buy and hold": lambda c: _equal(c.notna(), c)}
    out.update({f"price above {n}d average": _sma(n) for n in (20, 50, 100, 200)})
    out.update({f"average cross {f}/{s}": _cross(f, s) for f, s in ((10, 50), (20, 100), (50, 200))})
    out["MACD 12/26/9"] = _macd
    out.update({f"momentum {n}d": _momentum(n) for n in (7, 14, 30, 90, 180)})
    out.update({f"breakout {n}d": _breakout(n) for n in (20, 55, 100)})
    out["RSI14 dip buying"] = _rsi(14, 30, 50)
    out["RSI2 dip buying"] = _rsi(2, 10, 70)
    out["Bollinger dip buying"] = _bollinger
    out.update({f"top 3 coins by {n}d": _ranked(n, True) for n in (14, 30, 90)})
    out.update({f"bottom 3 coins by {n}d": _ranked(n, False) for n in (7, 30)})
    out["trend ensemble"] = weights
    return out


def net_returns(closes: pd.DataFrame, build: Weights, cost: float = COST) -> pd.Series:
    held = build(closes).shift(1).fillna(0.0)
    gross = (held * closes.pct_change(fill_method=None).fillna(0.0)).sum(axis=1)
    return gross - cost * held.diff().abs().sum(axis=1).fillna(0.0)


def carry_returns(funding: pd.DataFrame, filtered: bool = True, cost: float = 0.0032,
                  capital: float = 1.5) -> pd.Series:
    """`funding` holds each coin's total funding rate per day (NaN before listing)."""
    if filtered:
        on = (funding.rolling(7).mean() > 0).shift(1, fill_value=False)
    else:
        on = funding.notna().shift(1, fill_value=False)
    position = (on & funding.notna()).astype(float) / funding.shape[1]
    income = (position * funding.fillna(0.0)).sum(axis=1)
    trading = position.diff().abs()
    trading.iloc[0] = position.iloc[0]
    return (income - cost * trading.sum(axis=1)) / capital
