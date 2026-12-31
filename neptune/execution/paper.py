"""Simulated account for a linear perpetual: fills, fees, funding, marks."""
from dataclasses import dataclass, field
from decimal import Decimal

from neptune.execution.orders import Order

FEE = Decimal("0.0005")
SLIPPAGE = Decimal("0.0005")


@dataclass(frozen=True)
class Fill:
    symbol: str
    quantity: Decimal
    price: Decimal
    fee: Decimal


@dataclass
class PaperAccount:
    cash: Decimal
    positions: dict[str, Decimal] = field(default_factory=dict)
    entry: dict[str, Decimal] = field(default_factory=dict)

    def equity(self, prices: dict[str, Decimal]) -> Decimal:
        return self.cash + sum(
            (q * (prices.get(s, self.entry[s]) - self.entry[s]) for s, q in self.positions.items()), Decimal(0)
        )

    def fill(self, order: Order) -> Fill:
        side = 1 if order.quantity > 0 else -1
        price = order.price * (1 + side * SLIPPAGE)
        fee = abs(order.quantity) * price * FEE
        held = self.positions.get(order.symbol, Decimal(0))
        new = held + order.quantity
        entry = self.entry.get(order.symbol, price)
        if held * order.quantity < 0:  # closing part, or flipping
            closed = min(abs(held), abs(order.quantity))
            self.cash += closed * (price - entry) * (1 if held > 0 else -1)
            if abs(order.quantity) > abs(held):
                entry = price
        elif new != 0:
            entry = (abs(held) * entry + abs(order.quantity) * price) / abs(new)
        self.cash -= fee
        if new == 0:
            self.positions.pop(order.symbol, None)
            self.entry.pop(order.symbol, None)
        else:
            self.positions[order.symbol], self.entry[order.symbol] = new, entry
        return Fill(order.symbol, order.quantity, price, fee)

    def pay_funding(self, symbol: str, rate: Decimal, mark: Decimal) -> Decimal:
        """Longs pay a positive rate; returns the cash change."""
        change = -self.positions.get(symbol, Decimal(0)) * mark * rate
        self.cash += change
        return change
