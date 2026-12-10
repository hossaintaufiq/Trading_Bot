"""
Forward paper day trader. Replays ONE frozen rule on live hourly candles from FORWARD_START.

The rule is the one chosen in ADR-039, and it FAILED its final test. This exists to collect honest forward
evidence. It places no orders anywhere (S-01); every paper order is authorized by the RiskManager (S-04).
"""
from decimal import Decimal
from typing import Any, Dict, List, Optional

import pandas as pd

from app.brain.central_brain import CentralBrain
from app.database.decision_log import IDecisionLog, InMemoryDecisionLog
from app.risk.risk_manager import RiskManager
from app.simulation.intraday_backtest import candidates_for, run_portfolio
from app.strategies.intraday import Features, Rule, find_setups

RULE = Rule("breakout", {"k": 0.7, "trend": 20, "stop": 1.0}, 3.0)
FORWARD_START = pd.Timestamp("2026-12-11", tz="UTC")
HISTORY_DAYS = 40                      # warm-up needed by the 20-day trend filter
INITIAL = Decimal("1000")
BACKTEST = {
    "design_2019_2022_pct": 68.6,
    "validation_2023_2024_pct": 6.7,
    "final_test_2025_2026_pct": -11.5,
    "passed": False,
}


def watch_row(symbol: str, f: Features, now: pd.Timestamp) -> Dict[str, Any]:
    """What the rule is waiting for on this coin today."""
    today = now.floor("D")
    price = float(f.close[-1])
    row: Dict[str, Any] = {"symbol": symbol, "price": price, "buy_above": None, "status": "waiting_for_data"}
    if f.day.iloc[-1] != today:
        return row
    trigger = float(f.day_open[-1] + RULE.params["k"] * f.prev_range[-1])
    row["buy_above"] = trigger
    if any(f.day.iloc[s.idx] == today for s in find_setups(f, RULE)):
        row["status"] = "signalled_today"
    elif not f.trend_ok(int(RULE.params["trend"]))[-1]:
        row["status"] = "no_trade_downtrend"
    else:
        row["status"] = "watching"
    return row


def build_snapshot(frames: Dict[str, pd.DataFrame], now: pd.Timestamp, start: pd.Timestamp = FORWARD_START,
                   log: Optional[IDecisionLog] = None) -> Dict[str, Any]:
    log = log if log is not None else InMemoryDecisionLog()
    features = {s: Features(df) for s, df in frames.items()}
    cands = [c for s, f in features.items()
             for c in candidates_for(s, f, RULE, include_open=True) if c.fill_time >= start]
    still_open = {(c.symbol, c.fill_time) for c in cands if c.reason == "open"}
    risk_manager = RiskManager()
    brain = CentralBrain(frames, risk_manager, log, INITIAL)
    res = run_portfolio(cands, RULE.name, INITIAL, risk_manager=risk_manager,
                        authorize=brain.authorize, on_close=brain.on_close)
    trades: List[Dict[str, Any]] = [{
        "symbol": t.symbol,
        "entry_time": t.entry_time.isoformat(),
        "exit_time": None if (t.symbol, t.entry_time) in still_open else t.exit_time.isoformat(),
        "entry_price": float(t.entry_price),
        "exit_price": float(t.exit_price),
        "qty": float(t.qty),
        "fees": float(t.fees),
        "net_pnl": float(t.net_pnl),
        "reason": t.reason,
    } for t in sorted(res.trades, key=lambda t: t.entry_time, reverse=True)]
    data_through = min(df["timestamp"].iloc[-1] for df in frames.values()) + pd.Timedelta(hours=1)
    return {
        "status": "ok",
        "paper_only": True,
        "rule": RULE.name,
        "backtest": BACKTEST,
        "forward_start": start.date().isoformat(),
        "data_through": data_through.isoformat(),
        "stale": bool(now - data_through > pd.Timedelta(hours=2)),
        "initial": float(INITIAL),
        "equity": float(res.final),
        "net_pnl": float(res.final - INITIAL),
        "open_trades": len(still_open & {(t.symbol, t.entry_time) for t in res.trades}),
        "closed_trades": sum(1 for t in trades if t["exit_time"]),
        "blocked_by_risk_manager": res.rejections,
        "trades": trades[:100],
        "watchlist": [watch_row(s, f, now) for s, f in features.items()],
        "audit": brain.audit or None,
        "activity": [{k: d[k] for k in ("signal_id", "to_state", "reason", "timestamp")} for d in log.recent(30)],
    }
