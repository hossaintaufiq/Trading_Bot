"""What happened to each contract on the last rebalance day: bought, sold or held."""
from decimal import Decimal

from neptune.live.store import Store


def decisions(store: Store) -> dict:
    cycle = store.last_cycle(rebalance=True)
    if cycle is None:
        return {"time": None, "halted": False, "rows": []}
    positions: dict[str, Decimal] = {}
    traded: dict[str, Decimal] = {}
    value: dict[str, Decimal] = {}
    for f in store.fills(limit=1_000_000):
        quantity = Decimal(f["quantity"])
        positions[f["symbol"]] = positions.get(f["symbol"], Decimal(0)) + quantity
        if f["time"][:10] == cycle["time"][:10]:
            traded[f["symbol"]] = traded.get(f["symbol"], Decimal(0)) + quantity
            value[f["symbol"]] = value.get(f["symbol"], Decimal(0)) + abs(quantity) * Decimal(f["price"])
    signals = store.get("signals", {})
    rows = []
    for symbol in sorted(set(cycle["target"]) | set(traded) | {s for s, q in positions.items() if q}):
        delta, held = traded.get(symbol, Decimal(0)), positions.get(symbol, Decimal(0))
        rows.append({
            "symbol": symbol,
            # SKIP: wanted, but the order was too small for the exchange (or was refused).
            "action": "BUY" if delta > 0 else "SELL" if delta < 0 else "HOLD" if held else "SKIP",
            "position": "long" if held > 0 else "short" if held < 0 else "none",
            "weight": cycle["target"].get(symbol, 0.0),
            "traded_value": float(value.get(symbol, 0)),
            **signals.get(symbol, {}),
        })
    return {"time": cycle["time"], "halted": cycle["halted"], "rows": rows}
