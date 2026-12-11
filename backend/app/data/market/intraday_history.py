"""Hourly candles from Binance PUBLIC market data (no keys), closed candles only (A-09)."""
import time
from pathlib import Path

import httpx
import pandas as pd

OUT = Path(__file__).resolve().parents[4] / "storage" / "research" / "intraday"
SYMBOLS = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT",
           "ADAUSDT", "DOGEUSDT", "LTCUSDT", "LINKUSDT", "AVAXUSDT"]
URL = "https://api.binance.com/api/v3/klines"
HOUR_MS = 3_600_000


def fetch_hourly(symbol: str, since: str = "2019-01-01") -> pd.DataFrame:
    first = pd.Timestamp(since)
    if first.tzinfo is None:
        first = first.tz_localize("UTC")
    start = int(first.timestamp() * 1000)
    rows: list = []
    with httpx.Client(timeout=30) as client:
        while True:
            resp = client.get(URL, params=dict(symbol=symbol, interval="1h", startTime=start, limit=1000))
            resp.raise_for_status()
            batch = resp.json()
            rows += batch
            if len(batch) < 1000:
                break
            start = batch[-1][0] + HOUR_MS
            time.sleep(0.1)  # stay well inside the public rate limit
    if not rows:
        raise ValueError(f"no data returned for {symbol}")
    df = pd.DataFrame(rows).iloc[:, :6]
    df.columns = ["timestamp", "open", "high", "low", "close", "volume"]
    df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms", utc=True)
    df = df.astype({c: float for c in ["open", "high", "low", "close", "volume"]})
    closed = df["timestamp"] + pd.Timedelta(hours=1) <= pd.Timestamp.now(tz="UTC")
    return df[closed].drop_duplicates("timestamp").reset_index(drop=True)


def load_hourly(symbol: str) -> pd.DataFrame:
    return pd.read_parquet(OUT / f"{symbol}.parquet").sort_values("timestamp").reset_index(drop=True)
