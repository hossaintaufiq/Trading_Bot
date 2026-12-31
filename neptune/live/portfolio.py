"""Open positions rebuilt from the journal, marked at current prices."""
from decimal import Decimal

from neptune.live.store import Store


def open_positions(store: Store) -> dict[str, tuple[Decimal, Decimal]]:
    """symbol -> (signed quantity, average entry price)."""
    book: dict[str, tuple[Decimal, Decimal]] = {}
    for f in reversed(store.fills(limit=1_000_000)):  # oldest first
        quantity, price = Decimal(f["quantity"]), Decimal(f["price"])
        held, entry = book.get(f["symbol"], (Decimal(0), price))
        new = held + quantity
        if held == 0 or held * quantity > 0:
            entry = (abs(held) * entry + abs(quantity) * price) / abs(new)
        elif held * new < 0:  # flipped to the other side
            entry = price
        book[f["symbol"]] = (new, entry)
    return {s: v for s, v in book.items() if v[0] != 0}


def marked(store: Store, prices: dict[str, Decimal]) -> dict:
    rows = []
    for symbol, (quantity, entry) in open_positions(store).items():
        mark = prices.get(symbol, entry)
        pnl = quantity * (mark - entry)
        rows.append({
            "symbol": symbol, "side": "long" if quantity > 0 else "short", "quantity": float(quantity),
            "entry": float(entry), "mark": float(mark), "value": float(abs(quantity) * mark),
            "pnl": float(pnl), "pnl_pct": float(pnl / (abs(quantity) * entry)),
        })
    rows.sort(key=lambda r: r["value"], reverse=True)
    return {
        "rows": rows,
        "long": sum(r["value"] for r in rows if r["side"] == "long"),
        "short": sum(r["value"] for r in rows if r["side"] == "short"),
        "unrealised": sum(r["pnl"] for r in rows),
        "fees": float(sum((Decimal(f["fee"]) for f in store.fills(limit=1_000_000)), Decimal(0))),
    }
