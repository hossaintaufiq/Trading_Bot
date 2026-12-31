"""Synthetic market data for tests."""
import numpy as np
import pandas as pd

from neptune.data.panel import Panel, build_panel


def hourly(n: int, seed: int, start: str = "2023-01-01") -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    close = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, n)))
    volume = rng.uniform(1e5, 1e6, n)
    return pd.DataFrame({
        "open_time": pd.date_range(start, periods=n, freq="h", tz="UTC"),
        "open": close, "high": close * 1.01, "low": close * 0.99, "close": close,
        "quote_volume": volume, "trades": rng.integers(10, 100, n).astype(float),
        "taker_quote": volume * rng.uniform(0.3, 0.7, n),
    })


def funding(days: int, rate: float = 0.0001, start: str = "2023-01-01") -> pd.DataFrame:
    return pd.DataFrame({"time": pd.date_range(start, periods=days * 3, freq="8h", tz="UTC"), "rate": rate})


def panel(symbols: int = 30, days: int = 120) -> Panel:
    names = ["BTCUSDT"] + [f"C{i:02d}USDT" for i in range(symbols - 1)]
    return build_panel({s: (hourly(days * 24, i), funding(days)) for i, s in enumerate(names)})
