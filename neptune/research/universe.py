"""Point-in-time tradable universe."""
import pandas as pd

from neptune.data.panel import Panel


def tradable(panel: Panel, size: int = 60, lookback_days: int = 30) -> pd.DataFrame:
    """Boolean mask: the `size` most liquid contracts known at each decision time."""
    n = lookback_days * 24 // panel.hours
    alive = panel.close.notna()
    old_enough = alive.rolling(n, min_periods=n).sum() >= n
    liquidity = panel.quote_volume.rolling(n, min_periods=n).median()
    rank = liquidity.where(alive & old_enough).rank(axis=1, ascending=False, method="first")
    return rank <= size
