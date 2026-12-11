"""
Day-trading entry rules on closed 1h candles (docs/research/DAY_TRADING_PROTOCOL.md).

Every feature used at bar i is known at the close of bar i: daily values come from COMPLETED days (shift 1),
rolling hourly values end at i (channels end at i-1). Long-only; one signal per coin per UTC day.
"""
from dataclasses import dataclass
from itertools import product
from typing import Dict, List

import numpy as np
import pandas as pd

MIN_STOP_PCT = 0.0075


@dataclass(frozen=True)
class Rule:
    family: str                 # breakout | momentum | reversion | channel
    params: Dict[str, float]
    target_r: float

    @property
    def name(self) -> str:
        return self.family + "(" + ", ".join(f"{k}={v:g}" for k, v in self.params.items()) + ")"


@dataclass(frozen=True)
class Setup:
    idx: int                    # signal bar (closed); fill happens at the open of idx + 1
    price: float                # signal bar close
    stop: float
    target: float


def all_rules() -> List[Rule]:
    """The 54 pre-registered configurations."""
    rules = [Rule("breakout", {"k": k, "trend": t, "stop": s}, 3.0)
             for k, t, s in product((0.3, 0.5, 0.7), (0, 10, 20), (0.5, 1.0))]
    rules += [Rule("momentum", {"hour": h, "thr": m, "trend": t}, 3.0)
              for h, m, t in product((7, 11, 15), (0.3, 0.6), (0, 20))]
    rules += [Rule("reversion", {"z": z, "trend": t, "stop": s}, 2.0)
              for z, t, s in product((2.0, 2.5, 3.0), (0, 20), (1.0, 2.0))]
    rules += [Rule("channel", {"n": n, "vol": v, "trend": t}, 3.0)
              for n, v, t in product((24, 48, 96), (0, 1.5), (0, 20))]
    return rules


class Features:
    """Per-coin arrays, computed once and cached."""

    def __init__(self, df: pd.DataFrame):
        self.df = df.reset_index(drop=True)
        ts = self.df["timestamp"]
        self.day = ts.dt.floor("D")
        self.hour = ts.dt.hour.to_numpy()
        self.close = self.df["close"].to_numpy(float)
        daily = self.df.groupby(self.day).agg(open=("open", "first"), high=("high", "max"),
                                              low=("low", "min"), close=("close", "last"))
        self.daily = daily
        rng = daily["high"] - daily["low"]
        self.day_open = self._to_bars(daily["open"])
        self.prev_range = self._to_bars(rng.shift(1))
        self.avg_range = self._to_bars(rng.shift(1).rolling(10).mean())
        self._cache: Dict[str, np.ndarray] = {}

    def _to_bars(self, series: pd.Series) -> np.ndarray:
        return series.reindex(self.day).to_numpy(float)

    def trend_ok(self, days: int) -> np.ndarray:
        """Yesterday's close above its `days`-day average (all True when days == 0)."""
        if not days:
            return np.ones(len(self.close), dtype=bool)
        key = f"trend{days}"
        if key not in self._cache:
            c = self.daily["close"]
            up = (c > c.rolling(days).mean()).astype(float).shift(1)
            self._cache[key] = self._to_bars(up) == 1.0
        return self._cache[key]

    def rolling(self, kind: str, n: int) -> np.ndarray:
        key = f"{kind}{n}"
        if key not in self._cache:
            d = self.df
            series = {
                "mean": lambda: d["close"].rolling(n).mean(),
                "std": lambda: d["close"].rolling(n).std(),
                "high": lambda: d["high"].shift(1).rolling(n).max(),
                "low": lambda: d["low"].shift(1).rolling(n).min(),
                "volume": lambda: d["volume"].shift(1).rolling(n).mean(),
            }[kind]()
            self._cache[key] = series.to_numpy(float)
        return self._cache[key]


def find_setups(f: Features, rule: Rule) -> List[Setup]:
    p, c = rule.params, f.close
    if rule.family == "breakout":
        mask = c > f.day_open + p["k"] * f.prev_range
        stop = c - p["stop"] * f.prev_range
    elif rule.family == "momentum":
        mask = (f.hour == p["hour"]) & (c - f.day_open > p["thr"] * f.avg_range)
        stop = c - 0.5 * f.avg_range
    elif rule.family == "reversion":
        std = f.rolling("std", 24)
        mask = c < f.rolling("mean", 24) - p["z"] * std
        stop = c - p["stop"] * std
    elif rule.family == "channel":
        n = int(p["n"])
        mask = c > f.rolling("high", n)
        if p["vol"]:
            mask &= f.df["volume"].to_numpy(float) > p["vol"] * f.rolling("volume", 24)
        stop = f.rolling("low", n // 2)
    else:
        raise ValueError(f"unknown rule family: {rule.family}")

    mask = mask & f.trend_ok(int(p.get("trend", 0))) & (f.hour <= 22) & np.isfinite(stop)
    hits = np.flatnonzero(mask)
    if not len(hits):
        return []
    _, first = np.unique(f.day.to_numpy()[hits], return_index=True)
    out = []
    for i in hits[np.sort(first)]:
        price = float(c[i])
        s = min(float(stop[i]), price * (1 - MIN_STOP_PCT))
        if s > 0:
            out.append(Setup(int(i), price, s, price + rule.target_r * (price - s)))
    return out
