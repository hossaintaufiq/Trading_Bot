"""Turn archive zip files into typed DataFrames."""
import io
import zipfile

import pandas as pd

KLINE_COLS = [
    "open_time", "open", "high", "low", "close", "volume", "close_time",
    "quote_volume", "trades", "taker_base", "taker_quote", "ignore",
]
KLINE_KEEP = ["open_time", "open", "high", "low", "close", "quote_volume", "trades", "taker_quote"]


def _read(blob: bytes) -> pd.DataFrame:
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        raw = z.read(z.namelist()[0])
    # Newer files carry a header row, older ones do not.
    header = 0 if raw[:1].isalpha() else None
    return pd.read_csv(io.BytesIO(raw), header=header)


def _to_utc(ms: pd.Series) -> pd.Series:
    ms = ms.astype("int64")
    # Guard against microsecond stamps.
    ms = ms.where(ms < 10**14, ms // 1000)
    return pd.to_datetime(ms, unit="ms", utc=True)


def klines(blob: bytes) -> pd.DataFrame:
    df = _read(blob)
    df.columns = KLINE_COLS
    df = df[KLINE_KEEP].copy()
    df["open_time"] = _to_utc(df["open_time"])
    for col in KLINE_KEEP[1:]:
        df[col] = df[col].astype("float32" if col != "quote_volume" else "float64")
    return df


def funding(blob: bytes) -> pd.DataFrame:
    df = _read(blob)
    df.columns = ["calc_time", "interval_hours", "rate"]
    return pd.DataFrame({"time": _to_utc(df["calc_time"]), "rate": df["rate"].astype("float64")})
