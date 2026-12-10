"""Fetch 1h candles from Binance PUBLIC market data (no keys) into storage/research/intraday/."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.data.market.intraday_history import OUT, SYMBOLS, fetch_hourly  # noqa: E402

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for s in sys.argv[1:] or SYMBOLS:
        df = fetch_hourly(s)
        df.to_parquet(OUT / f"{s}.parquet")
        print(s, len(df), df["timestamp"].iloc[0], "->", df["timestamp"].iloc[-1], flush=True)
