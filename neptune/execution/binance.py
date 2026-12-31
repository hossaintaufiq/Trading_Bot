"""Binance USDT-M futures account. Testnet unless `live=True`.

Keys come from the environment and are never logged. One-way position mode.
"""
import hashlib
import hmac
import time
from datetime import datetime
from decimal import Decimal
from urllib.parse import urlencode

import httpx

from neptune.execution.orders import Order
from neptune.execution.paper import FEE, Fill
from neptune.live.store import Store

LIVE_URL = "https://fapi.binance.com"
TESTNET_URL = "https://demo-fapi.binance.com"
LEVERAGE = 3


class ExchangeError(RuntimeError):
    pass


def sign(params: dict, secret: str) -> str:
    query = urlencode(params)
    return f"{query}&signature={hmac.new(secret.encode(), query.encode(), hashlib.sha256).hexdigest()}"


class BinanceBroker:
    def __init__(self, key: str, secret: str, store: Store, live: bool = False,
                 client: httpx.Client | None = None):
        if not key or not secret:
            raise ExchangeError("BINANCE_API_KEY and BINANCE_API_SECRET are required")
        self._secret, self.store, self.live = secret, store, live
        self.client = client or httpx.Client(base_url=LIVE_URL if live else TESTNET_URL, timeout=30)
        self.client.headers["X-MBX-APIKEY"] = key
        self._leveraged: set[str] = set()

    def _call(self, method: str, path: str, **params):
        params.update(timestamp=int(time.time() * 1000), recvWindow=5000)
        r = self.client.request(method, f"{path}?{sign(params, self._secret)}")
        if r.status_code >= 400:
            # The body carries the exchange's reason; the URL (with signature) is left out.
            raise ExchangeError(f"{method} {path}: {r.status_code} {r.text[:200]}")
        return r.json()

    def check_account(self) -> None:
        if self._call("GET", "/fapi/v1/positionSide/dual")["dualSidePosition"]:
            raise ExchangeError("switch the futures account to one-way position mode")

    def settle(self, now: datetime, prices: dict) -> None:
        """The exchange settles funding itself."""

    def equity(self, prices: dict) -> Decimal:
        return Decimal(self._call("GET", "/fapi/v3/account")["totalMarginBalance"])

    def positions(self) -> dict[str, Decimal]:
        rows = self._call("GET", "/fapi/v3/positionRisk")
        return {r["symbol"]: Decimal(r["positionAmt"]) for r in rows if Decimal(r["positionAmt"]) != 0}

    def place(self, order: Order, now: datetime) -> None:
        if order.symbol not in self._leveraged and not order.reduce_only:
            self._call("POST", "/fapi/v1/leverage", symbol=order.symbol, leverage=LEVERAGE)
            self._leveraged.add(order.symbol)
        r = self._call(
            "POST", "/fapi/v1/order", symbol=order.symbol, type="MARKET",
            side="BUY" if order.quantity > 0 else "SELL", quantity=f"{abs(order.quantity):f}",
            reduceOnly="true" if order.reduce_only else "false", newOrderRespType="RESULT",
            # Same cycle and symbol give the same id, so a retry cannot double the order.
            newClientOrderId=f"nep-{now:%Y%m%d%H}-{order.symbol}"[:36],
        )
        done = Decimal(r.get("executedQty", "0"))
        if done:
            price = Decimal(r["avgPrice"])
            signed = done if order.quantity > 0 else -done
            self.store.record_fill(now, Fill(order.symbol, signed, price, done * price * FEE))  # fee estimated
