"""Pre-trade checks on a target portfolio (weights as fractions of equity)."""
from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass(frozen=True)
class Limits:
    max_gross: float = 2.0
    max_net: float = 0.10
    max_name: float = 0.10  # after leverage
    max_drawdown: float = 0.15  # halts trading until reset by hand
    max_daily_loss: float = 0.04
    max_data_age: timedelta = timedelta(hours=3)


@dataclass(frozen=True)
class Decision:
    weights: dict[str, float]
    halted: bool
    reasons: list[str]
    flatten: bool = False  # True: close everything. False with halted: hold.


def check(target: dict[str, float], equity: float, peak: float, day_start: float,
          data_time: datetime, now: datetime, limits: Limits = Limits()) -> Decision:
    """Return the weights that may be traded. A halt flattens the book."""
    reasons = []
    if equity <= 0 or equity < peak * (1 - limits.max_drawdown):
        return Decision({}, True, [f"drawdown limit: equity {equity:.2f}, peak {peak:.2f}"], True)
    if day_start > 0 and equity < day_start * (1 - limits.max_daily_loss):
        return Decision({}, True, [f"daily loss limit: equity {equity:.2f}, day start {day_start:.2f}"], True)
    if now - data_time > limits.max_data_age:
        # Stale data: hold what we have rather than trade on it.
        return Decision({}, True, [f"stale data: last bar {data_time.isoformat()}"])

    weights = {}
    for symbol, w in target.items():
        clipped = max(-limits.max_name, min(limits.max_name, w))
        if clipped != w:
            reasons.append(f"{symbol} clipped to {clipped:+.3f}")
        if clipped:
            weights[symbol] = clipped
    gross = sum(abs(w) for w in weights.values())
    if gross > limits.max_gross:
        weights = {s: w * limits.max_gross / gross for s, w in weights.items()}
        reasons.append(f"gross {gross:.2f} scaled to {limits.max_gross}")
    net = sum(weights.values())
    if abs(net) > limits.max_net:
        side = 1 if net > 0 else -1
        heavy = sum(abs(w) for w in weights.values() if w * side > 0)
        keep = (heavy - (abs(net) - limits.max_net)) / heavy
        weights = {s: w * keep if w * side > 0 else w for s, w in weights.items()}
        reasons.append(f"net {net:+.2f} reduced to the limit")
    return Decision(weights, False, reasons)
