"""Turn target weights into exchange orders. Money is Decimal here."""
from dataclasses import dataclass
from decimal import ROUND_DOWN, Decimal


@dataclass(frozen=True)
class Filters:
    step: Decimal = Decimal("0.001")
    min_notional: Decimal = Decimal("5")


@dataclass(frozen=True)
class Order:
    symbol: str
    quantity: Decimal  # positive buys, negative sells
    price: Decimal  # reference price used to size it
    reduce_only: bool = False


def plan(weights: dict[str, float], equity: Decimal, positions: dict[str, Decimal],
         prices: dict[str, Decimal], filters: dict[str, Filters] | None = None) -> list[Order]:
    """Orders that move `positions` to `weights`. Reducing orders come first."""
    filters = filters or {}
    orders = []
    for symbol in sorted(set(weights) | set(positions)):
        price = prices.get(symbol)
        if price is None or price <= 0:
            continue  # cannot price it, leave it and let the runner report it
        f = filters.get(symbol, Filters())
        held = positions.get(symbol, Decimal(0))
        target = Decimal(str(weights.get(symbol, 0.0))) * equity / price
        delta = target - held
        units = (abs(delta) / f.step).to_integral_value(rounding=ROUND_DOWN) * f.step
        closing = target == 0 and held != 0
        if closing:
            units = abs(held)
        if units == 0 or (units * price < f.min_notional and not closing):
            continue
        quantity = units if delta > 0 else -units
        reduce_only = held != 0 and held * quantity < 0 and abs(quantity) <= abs(held)
        orders.append(Order(symbol, quantity, price, reduce_only))
    return sorted(orders, key=lambda o: not o.reduce_only)
