"""Candidate signals. Higher value means "prefer long". All use data up to T_t only."""
from collections.abc import Callable

import numpy as np
import pandas as pd

from neptune.data.panel import Panel

Signal = Callable[[Panel], pd.DataFrame]


def _n(p: Panel, days: float) -> int:
    """Number of bars covering `days`."""
    return max(1, round(days * 24 / p.hours))


def _returns(p: Panel) -> pd.DataFrame:
    return p.close.pct_change(fill_method=None)


def momentum(days: int) -> Signal:
    return lambda p: p.close / p.close.shift(_n(p, days)) - 1


def reversal(days: int) -> Signal:
    return lambda p: -(p.close / p.close.shift(_n(p, days)) - 1)


def carry(days: int) -> Signal:
    """Long contracts whose longs are being paid (negative funding)."""
    return lambda p: -p.funding.shift(1).rolling(_n(p, days), min_periods=1).sum().where(p.close.notna())


def flow(days: int) -> Signal:
    """Share of traded value that was aggressive buying, centred on one half."""
    def signal(p: Panel) -> pd.DataFrame:
        n = _n(p, days)
        return p.taker_quote.rolling(n).sum() / p.quote_volume.rolling(n).sum() - 0.5
    return signal


def low_vol(days: int = 30) -> Signal:
    return lambda p: -_returns(p).rolling(_n(p, days)).std()


def low_beta(days: int = 60, market: str = "BTCUSDT") -> Signal:
    def signal(p: Panel) -> pd.DataFrame:
        r = _returns(p)
        n = _n(p, days)
        m = r[market]
        cov = r.rolling(n).cov(m)
        return -cov.div(m.rolling(n).var(), axis=0)
    return signal


def near_high(days: int = 30) -> Signal:
    return lambda p: p.close / p.high.rolling(_n(p, days)).max() - 1


def volume_surge(short: int = 3, long: int = 30) -> Signal:
    def signal(p: Panel) -> pd.DataFrame:
        v = p.quote_volume
        return v.rolling(_n(p, short)).mean() / v.rolling(_n(p, long)).mean()
    return signal


def illiquidity(days: int = 30) -> Signal:
    """Amihud: price move per unit of traded value."""
    def signal(p: Panel) -> pd.DataFrame:
        move = _returns(p).abs() / p.quote_volume.replace(0, np.nan)
        return move.rolling(_n(p, days)).mean()
    return signal


def range_position(days: int = 7) -> Signal:
    """Where closes sit inside each bar's range, averaged."""
    def signal(p: Panel) -> pd.DataFrame:
        spread = (p.high - p.low).replace(0, np.nan)
        return ((p.close - p.low) / spread - 0.5).rolling(_n(p, days), min_periods=1).mean()
    return signal


def overnight_drift(days: int = 30) -> Signal:
    """Persistence of the first-hour move after each decision time."""
    def signal(p: Panel) -> pd.DataFrame:
        gap = (p.fill / p.close - 1).shift(1)  # fill t is after T_t, so lag one bar
        return gap.rolling(_n(p, days)).mean()
    return signal


def trade_size(days: int = 7) -> Signal:
    """Average value per trade relative to its own quarter: a proxy for large players."""
    def signal(p: Panel) -> pd.DataFrame:
        size = p.quote_volume / p.trades.replace(0, np.nan)
        return size.rolling(_n(p, days)).mean() / size.rolling(_n(p, 90)).mean()
    return signal


CANDIDATES: dict[str, Signal] = {
    "momentum_7d": momentum(7),
    "momentum_14d": momentum(14),
    "momentum_30d": momentum(30),
    "momentum_90d": momentum(90),
    "reversal_1d": reversal(1),
    "reversal_3d": reversal(3),
    "carry_1d": carry(1),
    "carry_7d": carry(7),
    "flow_1d": flow(1),
    "flow_7d": flow(7),
    "low_vol_30d": low_vol(30),
    "low_beta_60d": low_beta(60),
    "near_high_30d": near_high(30),
    "volume_surge": volume_surge(),
    "illiquidity_30d": illiquidity(30),
    "range_position_7d": range_position(7),
    "overnight_drift_30d": overnight_drift(30),
    "trade_size_7d": trade_size(7),
}
