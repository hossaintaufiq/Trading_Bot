"""Dashboard API. It only reads: there is no endpoint that can place an order."""
import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from neptune import settings
from neptune.live import gate
from neptune.live.decisions import decisions
from neptune.live.market import Market
from neptune.live.portfolio import marked, open_positions
from neptune.live.store import Store
from neptune.research.timemachine import trade_report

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


@app.get("/api/decisions")
def last_decisions(mode: str = Mode):
    return decisions(_store(mode))


def recent_closes(symbol: str, days: int = 90):
    """Completed hourly closes from the public API."""
    end = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    return Market().klines(symbol, end - timedelta(days=days), end)["close"].to_numpy()


@app.get("/api/timemachine")
def time_machine(
    symbol: str = Query(pattern="^[A-Z0-9]{2,20}USDT$"),
    side: str = Query("long", pattern="^(long|short)$"),
    hours: int = Query(24, ge=1, le=168),
    stake: float = Query(100, gt=0, le=1_000_000),
):
    try:
        return trade_report(recent_closes(symbol), side, hours, stake)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except Exception as exc:
        raise HTTPException(502, f"could not load prices for {symbol}") from exc


def market_data(path: str, **params):
    """Public exchange data; a failure becomes a 502 rather than a crash."""
    try:
        return Market().get(path, **params)
    except Exception as exc:
        raise HTTPException(502, "exchange data is unavailable") from exc


@app.get("/api/positions")
def positions(mode: str = Mode):
    prices = {t["symbol"]: Decimal(t["price"]) for t in market_data("/fapi/v1/ticker/price")}
    return marked(_store(mode), prices)


@app.get("/api/candles")
def candles(
    symbol: str = Query(pattern="^[A-Z0-9]{2,20}USDT$"),
    interval: str = Query("1h", pattern="^(15m|1h|4h|1d)$"),
    mode: str = Mode,
):
    rows = market_data("/fapi/v1/klines", symbol=symbol, interval=interval, limit=500)
    funding = market_data("/fapi/v1/fundingRate", symbol=symbol, limit=200)
    store = _store(mode)
    position = open_positions(store).get(symbol)
    return {
        "symbol": symbol,
        "interval": interval,
        # [open time ms, open, high, low, close, traded value in USDT]
        "candles": [[r[0], *(float(v) for v in r[1:5]), float(r[7])] for r in rows],
        "funding": [[f["fundingTime"], float(f["fundingRate"])] for f in funding],
        "fills": [
            {"time": f["time"], "quantity": float(f["quantity"]), "price": float(f["price"])}
            for f in store.fills(limit=1_000_000) if f["symbol"] == symbol
        ],
        "position": None if position is None else {"quantity": float(position[0]), "entry": float(position[1])},
    }


@app.get("/api/holdout")
def holdout_curve():
    """Growth of 1,000 over the unseen period, from the recorded daily returns."""
    result = _result("holdout.json")
    if result is None:
        return {"points": []}
    equity, peak, points = 1000.0, 1000.0, []
    for day, net in sorted(result["daily_net"].items()):
        equity *= 1 + net
        peak = max(peak, equity)
        points.append({"time": day[:10], "equity": round(equity, 2), "drawdown": round(equity / peak - 1, 4)})
    return {"points": points}
