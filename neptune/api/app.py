"""Dashboard API. It only reads: there is no endpoint that can place an order."""
import json
from pathlib import Path

from fastapi import FastAPI, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from neptune import settings
from neptune.live import gate
from neptune.live.store import Store

STATIC = Path(__file__).parent / "static"
app = FastAPI(title="NEPTUNE", version="2.0.0")
app.mount("/static", StaticFiles(directory=STATIC), name="static")


def _store(mode: str) -> Store:
    return Store(settings.journal(mode))


def _result(name: str):
    path = gate.RESULTS / name
    return json.loads(path.read_text()) if path.exists() else None


Mode = Query("paper", pattern="^(paper|testnet|live)$")


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/api/status")
def status(mode: str = Mode):
    store = _store(mode)
    curve = store.equity_curve()
    holdout = _result("holdout.json")
    return {
        "equity": str(curve[-1][1]) if curve else None,
        "start": str(curve[0][1]) if curve else None,
        "halt": store.get("halt"),
        "last_cycle": store.last_cycle(),
        "strategy": _result("selection.json"),
        "holdout": None if holdout is None else {k: holdout[k] for k in ("passed", "checks", "summary")},
        "live_blockers": gate.blockers(_store("paper")),
    }


@app.get("/api/equity")
def equity(mode: str = Mode):
    return [{"time": t, "equity": float(e)} for t, e in _store(mode).equity_curve()]


@app.get("/api/fills")
def fills(mode: str = Mode, limit: int = Query(100, ge=1, le=1000)):
    return _store(mode).fills(limit)
