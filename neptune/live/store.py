"""SQLite journal: every cycle, fill and equity mark, for audit and recovery."""
import json
import sqlite3
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from neptune.execution.paper import Fill, PaperAccount

SCHEMA = """
CREATE TABLE IF NOT EXISTS equity (time TEXT PRIMARY KEY, equity TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS fills (time TEXT, symbol TEXT, quantity TEXT, price TEXT, fee TEXT);
CREATE TABLE IF NOT EXISTS cycles (time TEXT, halted INTEGER, reasons TEXT, target TEXT);
CREATE TABLE IF NOT EXISTS state (key TEXT PRIMARY KEY, value TEXT NOT NULL);
"""


class Store:
    def __init__(self, path: Path | str):
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.executescript(SCHEMA)

    def get(self, key: str, default=None):
        row = self.db.execute("SELECT value FROM state WHERE key=?", (key,)).fetchone()
        return json.loads(row[0]) if row else default

    def set(self, key: str, value) -> None:
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO state VALUES (?,?)", (key, json.dumps(value)))

    def load_account(self, starting_cash: Decimal) -> PaperAccount:
        raw = self.get("account")
        if raw is None:
            return PaperAccount(starting_cash)
        dec = lambda d: {k: Decimal(v) for k, v in d.items()}  # noqa: E731
        return PaperAccount(Decimal(raw["cash"]), dec(raw["positions"]), dec(raw["entry"]))

    def save_account(self, a: PaperAccount) -> None:
        text = lambda d: {k: str(v) for k, v in d.items()}  # noqa: E731
        self.set("account", {"cash": str(a.cash), "positions": text(a.positions), "entry": text(a.entry)})

    def record_fill(self, when: datetime, f: Fill) -> None:
        with self.db:
            self.db.execute("INSERT INTO fills VALUES (?,?,?,?,?)",
                            (when.isoformat(), f.symbol, str(f.quantity), str(f.price), str(f.fee)))

    def record_equity(self, when: datetime, equity: Decimal) -> None:
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO equity VALUES (?,?)", (when.isoformat(), str(equity)))

    def record_cycle(self, when: datetime, halted: bool, reasons: list[str], target: dict) -> None:
        with self.db:
            self.db.execute("INSERT INTO cycles VALUES (?,?,?,?)",
                            (when.isoformat(), int(halted), json.dumps(reasons), json.dumps(target)))

    def equity_curve(self) -> list[tuple[str, Decimal]]:
        return [(t, Decimal(e)) for t, e in self.db.execute("SELECT time, equity FROM equity ORDER BY time")]

    def fills(self, limit: int = 100) -> list[dict]:
        rows = self.db.execute("SELECT * FROM fills ORDER BY rowid DESC LIMIT ?", (limit,))
        return [dict(zip(("time", "symbol", "quantity", "price", "fee"), r)) for r in rows]

    def last_cycle(self, rebalance: bool = False) -> dict | None:
        """With rebalance=True, skip hourly limit checks, which carry no target."""
        where = "WHERE target != '{}' OR halted = 1" if rebalance else ""
        row = self.db.execute(f"SELECT * FROM cycles {where} ORDER BY rowid DESC LIMIT 1").fetchone()
        if not row:
            return None
        return {"time": row[0], "halted": bool(row[1]), "reasons": json.loads(row[2]), "target": json.loads(row[3])}
