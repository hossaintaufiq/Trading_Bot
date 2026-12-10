"""
Daily trend strategy views (ADR-037).

Files are loaded and backtests run in a worker thread, once per new daily candle, then served from memory:
request handlers never block the server or re-read Parquet.
"""
import asyncio
from decimal import Decimal
from typing import Any, Callable, Dict, Tuple

from fastapi import APIRouter

from app.data.market.daily_history import refresh_if_stale
from app.simulation.daily_trend_backtest import (
    FEE, buy_and_hold, load_daily, run_account, run_portfolio, run_sleeve,
)
from app.strategies.daily_trend import DailyTrendConfig, DailyTrendStrategy, compute_positions

router = APIRouter(prefix="/api/v1/daily-trend", tags=["Daily Trend"])
SYMBOLS = ["BTCUSDT", "ETHUSDT", "BNBUSDT"]
STARTS = ("2024-01-01", "2025-01-01", "2026-01-01")
CACHE_SECONDS = 300

_cache: Dict[str, Tuple[float, Any]] = {}
_lock = asyncio.Lock()


async def cached(key: str, build: Callable[[], Any]) -> Any:
    """Return a recent result, or refresh market data and rebuild it off the event loop."""
    async with _lock:
        now = asyncio.get_running_loop().time()
        hit = _cache.get(key)
        if hit and now - hit[0] < CACHE_SECONDS:
            return hit[1]

        def work() -> Any:
            for symbol in SYMBOLS:
                refresh_if_stale(symbol)
            return build()

        value = await asyncio.to_thread(work)
        _cache[key] = (now, value)
        return value


def build_summary() -> Dict[str, Any]:
    strategy = DailyTrendStrategy()
    out: Dict[str, Any] = {"strategy_id": strategy.strategy_id, "paper_only": True, "periods": {}, "current": []}
    for label, a, b in [("train_2018_2023", "2018-01-01", "2023-12-31"),
                        ("test_2024_2026", "2024-01-01", "2026-12-31")]:
        r = run_portfolio(SYMBOLS, a, b)
        curve = r["equity_curve"]
        out["periods"][label] = {
            "net_return_pct": float(r["net_return_pct"]), "max_drawdown_pct": float(r["max_drawdown_pct"]),
            "trades": len(r["trades"]), "wins": sum(1 for t in r["trades"] if t.net_pnl > 0),
            "fees": float(r["total_fees"]), "buy_hold_pct": float(buy_and_hold(SYMBOLS, a, curve[-1][0])),
            "equity_curve": [{"date": d, "equity": float(e)} for d, e in curve[:: max(1, len(curve) // 400)]],
        }
    for symbol in SYMBOLS:
        df = load_daily(symbol)
        out["current"].append({"symbol": symbol, "as_of": df["timestamp"].iloc[-1].strftime("%Y-%m-%d"),
                               "last_close": float(df["close"].iloc[-1]),
                               "position": "LONG" if strategy.position_state(df) == 1 else "FLAT"})
    return out


def build_agent_view(symbol: str) -> Dict[str, Any]:
    """Every BUY/SELL the paper agent made on `symbol`, plus its next trigger levels."""
    df = load_daily(symbol)
    cfg = DailyTrendConfig()
    result = run_sleeve(symbol, df, Decimal("1000"), cfg)
    closes = [float(x) for x in df["close"]]
    pos = compute_positions(closes, cfg.entry_lookback, cfg.exit_lookback)
    markers = []
    for t in result.trades:
        markers.append({"time": t.entry_time, "side": "BUY", "price": float(t.entry_price)})
        markers.append({"time": t.exit_time, "side": "SELL", "price": float(t.exit_price),
                        "pct": float((t.exit_price / t.entry_price * (1 - FEE) / (1 + FEE) - 1) * 100)})
    # Open position (bought, not yet sold): last flat->long flip, filled at the following open.
    if pos[-1] == 1:
        j = len(pos) - 1
        while j > 0 and pos[j - 1] == 1:
            j -= 1
        if j + 1 < len(df):
            markers.append({"time": df["timestamp"].iloc[j + 1].strftime("%Y-%m-%d"), "side": "BUY",
                            "price": float(df["open"].iloc[j + 1]), "open": True})
    return {
        "symbol": symbol, "as_of": df["timestamp"].iloc[-1].strftime("%Y-%m-%d"),
        "position": "LONG" if pos[-1] == 1 else "FLAT", "last_close": closes[-1],
        "buy_above": max(closes[-cfg.entry_lookback:]), "sell_below": min(closes[-cfg.exit_lookback:]),
        "markers": markers,
    }


@router.get("")
async def summary() -> Dict[str, Any]:
    return await cached("summary", build_summary)


@router.get("/agent/{symbol}")
async def agent_view(symbol: str) -> Dict[str, Any]:
    symbol = symbol.upper()
    if symbol not in SYMBOLS:
        return {"error": "unsupported symbol"}
    return await cached(f"agent:{symbol}", lambda: build_agent_view(symbol))


@router.get("/account")
async def account(start: str = STARTS[0]) -> Dict[str, Any]:
    """Paper-money account: cash, coins and total value after every agent trade, opened flat on `start`."""
    if start not in STARTS:
        return {"error": f"start must be one of {', '.join(STARTS)}"}
    return await cached(f"account:{start}", lambda: run_account(SYMBOLS, start, Decimal("1000")))
