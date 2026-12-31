"""Resample one contract's hourly klines into decision periods.

Period t ends at boundary T_t. A decision made at T_t uses only hours that closed
by T_t and fills at the close of the first hour after it.
"""
import pandas as pd


def to_bars(hourly: pd.DataFrame, hours: int = 24) -> pd.DataFrame:
    """Rows are indexed by the decision time T_t (UTC)."""
    h = hourly.set_index("open_time")
    step = f"{hours}h"
    # An hour opening at 23:00 belongs to the period decided at the next 00:00.
    boundary = h.index.floor(step) + pd.Timedelta(hours=hours)
    g = h.groupby(boundary)
    bars = pd.DataFrame({
        "close": g["close"].last(),
        "high": g["high"].max(),
        "low": g["low"].min(),
        "quote_volume": g["quote_volume"].sum(),
        "taker_quote": g["taker_quote"].sum(),
        "trades": g["trades"].sum(),
    })
    fill = h["close"][h.index == h.index.floor(step)]
    bars["fill"] = fill.reindex(bars.index)
    bars.index.name = "time"
    return bars


def funding_between_fills(funding: pd.DataFrame, index: pd.DatetimeIndex, hours: int = 24) -> pd.Series:
    """Funding paid by a long held from fill t to fill t+1, labelled t.

    Fill t happens at T_t + 1h, so a settlement belongs to t when it falls in
    (T_t + 1h, T_t + 1h + period].
    """
    if funding.empty:
        return pd.Series(0.0, index=index)
    # Settlement stamps can be a few seconds late; round to the hour first.
    stamp = funding["time"].dt.round("h")
    label = (stamp - pd.Timedelta(hours=1, seconds=1)).dt.floor(f"{hours}h")
    return funding["rate"].groupby(label).sum().reindex(index, fill_value=0.0)


def funding_known_at(funding: pd.DataFrame, index: pd.DatetimeIndex, hours: int = 24) -> pd.Series:
    """Funding settled in the period ending at T_t, settlements at T_t included.

    This is what a decision may use. `funding_between_fills` is what a position
    pays, and reaches one hour past the decision.
    """
    if funding.empty:
        return pd.Series(0.0, index=index)
    stamp = funding["time"].dt.round("h")
    label = stamp.dt.ceil(f"{hours}h")
    return funding["rate"].groupby(label).sum().reindex(index, fill_value=0.0)
