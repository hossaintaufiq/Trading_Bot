"""
Where the Central Brain records state transitions (A-03: the brain depends on the interface, not on SQLite).
Writes are idempotent by decision_id, so replaying the same candles never duplicates history.
"""
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any, Dict, List, Protocol

DEFAULT_PATH = Path(__file__).resolve().parents[3] / "storage" / "db" / "neptune_paper.db"
_FIELDS = ("decision_id", "signal_id", "from_state", "to_state", "reason", "agent_outputs_json", "timestamp")


class IDecisionLog(Protocol):
    def record(self, decision_id: str, signal_id: str, from_state: str, to_state: str, reason: str,
               agent_outputs: Dict[str, Any], timestamp: str) -> None: ...

    def recent(self, limit: int = 50) -> List[Dict[str, Any]]: ...


class InMemoryDecisionLog:
    def __init__(self) -> None:
        self.rows: Dict[str, Dict[str, Any]] = {}

    def record(self, decision_id, signal_id, from_state, to_state, reason, agent_outputs, timestamp) -> None:
        self.rows.setdefault(decision_id, dict(
            decision_id=decision_id, signal_id=signal_id, from_state=from_state, to_state=to_state,
            reason=reason, agent_outputs=agent_outputs, timestamp=timestamp))

    def recent(self, limit: int = 50) -> List[Dict[str, Any]]:
        return list(self.rows.values())[::-1][:limit]


class SqliteDecisionLog:
    def __init__(self, path: Path = DEFAULT_PATH) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS brain_decisions (
                id INTEGER PRIMARY KEY AUTOINCREMENT, decision_id TEXT NOT NULL UNIQUE, signal_id TEXT,
                from_state TEXT NOT NULL, to_state TEXT NOT NULL, reason TEXT NOT NULL,
                agent_outputs_json TEXT, timestamp TEXT NOT NULL)""")

    def record(self, decision_id, signal_id, from_state, to_state, reason, agent_outputs, timestamp) -> None:
        values = (decision_id, signal_id, from_state, to_state, reason,
                  json.dumps(agent_outputs, default=str), timestamp)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute(f"INSERT OR IGNORE INTO brain_decisions ({', '.join(_FIELDS)}) VALUES (?,?,?,?,?,?,?)", values)

    def recent(self, limit: int = 50) -> List[Dict[str, Any]]:
        with closing(sqlite3.connect(self.path)) as db:
            rows = db.execute(f"SELECT {', '.join(_FIELDS)} FROM brain_decisions ORDER BY id DESC LIMIT ?",
                              (limit,)).fetchall()
        out = []
        for row in rows:
            item = dict(zip(_FIELDS, row))
            item["agent_outputs"] = json.loads(item.pop("agent_outputs_json") or "{}")
            out.append(item)
        return out
