"""Recent market data from Binance's public futures API (no keys needed)."""
import time
from datetime import datetime, timezone
from decimal import Decimal

import httpx
import pandas as pd

from neptune.data.panel import Panel, build_panel
from neptune.data.universe import is_crypto_perp
from neptune.execution.orders import Filters

BASE = "https://fapi.binance.com"
HOUR_MS = 3_600_000


class Market:
    def __init__(self, client: httpx.Client | None = None, base: str = BASE):
        self.client = client or httpx.Client(base_url=base, timeout=30)

    def get(self, path: str, **params):
        for attempt in range(5):
            r = self.client.get(path, params=params)
            if r.status_code == 429 or r.status_code >= 500:
                time.sleep(int(r.headers.get("retry-after", 2**attempt)))
                continue
            r.raise_for_status()
            # Stay well inside the per-minute request weight.
            if int(r.headers.get("x-mbx-used-weight-1m", 0)) > 1800:
                time.sleep(20)
            return r.json()
        raise RuntimeError(f"exchange unavailable: {path}")

    def filters(self) -> dict[str, Filters]:
        """Lot size and minimum notional of every contract currently trading."""
        out = {}
        for s in self.get("/fapi/v1/exchangeInfo")["symbols"]:
            if s["status"] != "TRADING" or s["contractType"] != "PERPETUAL" or not is_crypto_perp(s["symbol"]):
                continue
            by_type = {f["filterType"]: f for f in s["filters"]}
            out[s["symbol"]] = Filters(
                step=Decimal(by_type["MARKET_LOT_SIZE"]["stepSize"]),
                min_notional=Decimal(by_type.get("MIN_NOTIONAL", {}).get("notional", "5")),
            )
        return out

    def liquid_symbols(self, allowed, limit: int = 150) -> list[str]:
        rows = [t for t in self.get("/fapi/v1/ticker/24hr") if t["symbol"] in allowed]
        rows.sort(key=lambda t: float(t["quoteVolume"]), reverse=True)
        top = [t["symbol"] for t in rows[:limit]]
        return top if "BTCUSDT" in top else ["BTCUSDT", *top]

    def prices(self) -> dict[str, Decimal]:
        return {t["symbol"]: Decimal(t["price"]) for t in self.get("/fapi/v1/ticker/price")}

    def klines(self, symbol: str, start: datetime, end: datetime) -> pd.DataFrame:
        """Closed hourly bars with start <= open_time and close <= end."""
        rows, since, until = [], int(start.timestamp() * 1000), int(end.timestamp() * 1000)
        while since < until:
            page = self.get("/fapi/v1/klines", symbol=symbol, interval="1h", startTime=since,
                            endTime=until - 1, limit=1000)
            rows.extend(page)
            if len(page) < 1000:
                break
            since = page[-1][0] + HOUR_MS
        rows = [r for r in rows if r[0] + HOUR_MS <= until]
        return pd.DataFrame({
            "open_time": pd.to_datetime([r[0] for r in rows], unit="ms", utc=True),
            **{name: [float(r[i]) for r in rows] for name, i in
               (("open", 1), ("high", 2), ("low", 3), ("close", 4), ("quote_volume", 7),
                ("trades", 8), ("taker_quote", 10))},
        })

    def funding(self, symbol: str, start: datetime) -> pd.DataFrame:
        rows, since = [], int(start.timestamp() * 1000)
        while True:  # hourly-funding contracts exceed one page within weeks
            page = self.get("/fapi/v1/fundingRate", symbol=symbol, startTime=since, limit=1000)
            rows.extend(page)
            if len(page) < 1000:
                break
            since = page[-1]["fundingTime"] + 1
            time.sleep(0.6)  # this endpoint allows 500 calls per 5 minutes
        return pd.DataFrame({
            "time": pd.to_datetime([r["fundingTime"] for r in rows], unit="ms", utc=True),
            "rate": [float(r["fundingRate"]) for r in rows],
        })

    def panel(self, symbols: list[str], days: int, hours: int = 24, now: datetime | None = None) -> Panel:
        """Panel of completed periods only; the period still forming is left out."""
        now = now or datetime.now(timezone.utc)
        end = pd.Timestamp(now).floor(f"{hours}h").to_pydatetime()
        start = end - pd.Timedelta(days=days)
        data = {}
        for symbol in symbols:
            bars = self.klines(symbol, start, end)
            if len(bars):
                data[symbol] = (bars, self.funding(symbol, start))
                time.sleep(0.05)
        return build_panel(data, hours)
