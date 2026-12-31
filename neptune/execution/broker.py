"""What the runner needs from an account, and the paper implementation."""
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Protocol

from neptune.execution.orders import Order
from neptune.live.store import Store


class Broker(Protocol):
    def settle(self, now: datetime, prices: dict[str, Decimal]) -> None: ...
    def equity(self, prices: dict[str, Decimal]) -> Decimal: ...
    def positions(self) -> dict[str, Decimal]: ...
    def place(self, order: Order, now: datetime) -> None: ...


class PaperBroker:
    def __init__(self, store: Store, market, starting_cash: Decimal = Decimal(1000)):
        self.store, self.market = store, market
        self.account = store.load_account(starting_cash)

    def settle(self, now: datetime, prices: dict[str, Decimal]) -> None:
        """Apply funding settled since the last cycle, marked at the current price."""
        since = self.store.get("funding_since")
        if since:
            start = datetime.fromisoformat(since) + timedelta(milliseconds=1)
            for symbol in list(self.account.positions):
                rows = self.market.funding(symbol, start)
                for when, rate in zip(rows["time"], rows["rate"]):
                    if when <= now:
                        self.account.pay_funding(symbol, Decimal(str(rate)),
                                                 prices.get(symbol, self.account.entry[symbol]))
        self.store.set("funding_since", now.isoformat())
        self.store.save_account(self.account)

    def equity(self, prices: dict[str, Decimal]) -> Decimal:
        return self.account.equity(prices)

    def positions(self) -> dict[str, Decimal]:
        return dict(self.account.positions)

    def place(self, order: Order, now: datetime) -> None:
        fill = self.account.fill(order)
        self.store.save_account(self.account)
        self.store.record_fill(now, fill)
