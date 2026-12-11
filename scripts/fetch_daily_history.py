"""
Fetch long daily history from Binance PUBLIC market data (no keys) into storage/research/daily/.

Usage: fetch_daily_history.py                 the three dashboard coins
       fetch_daily_history.py --universe      every coin used by universe_test.py
       fetch_daily_history.py SYMBOL ...      specific coins
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.data.market.daily_history import OUT, fetch  # noqa: E402

# Includes delisted coins. LUNA is downloaded but excluded by universe_test.py (spliced price series).
UNIVERSE = [
    "ADAUSDT", "ALGOUSDT", "ATOMUSDT", "AVAXUSDT", "BATUSDT", "BNBUSDT",
    "BTCUSDT", "BTSUSDT", "DASHUSDT", "DOGEUSDT", "DOTUSDT", "EOSUSDT",
    "ETCUSDT", "ETHUSDT", "FTTUSDT", "ICXUSDT", "IOTAUSDT", "LINKUSDT",
    "LTCUSDT", "LUNAUSDT", "MATICUSDT", "NANOUSDT", "NEOUSDT", "OMGUSDT",
    "ONTUSDT", "QTUMUSDT", "SOLUSDT", "THETAUSDT", "TRXUSDT", "VETUSDT",
    "WAVESUSDT", "XEMUSDT", "XLMUSDT", "XMRUSDT", "XRPUSDT", "ZECUSDT",
    "ZILUSDT",
]

if __name__ == "__main__":
    args = sys.argv[1:]
    symbols = UNIVERSE if args == ["--universe"] else args or ["BTCUSDT", "ETHUSDT", "BNBUSDT"]
    OUT.mkdir(parents=True, exist_ok=True)
    for s in symbols:
        df = fetch(s)
        df.to_parquet(OUT / f"{s}.parquet")
        print(s, len(df), df["timestamp"].iloc[0].date(), df["timestamp"].iloc[-1].date())
