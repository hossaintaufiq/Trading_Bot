"""
Day-trading portfolio backtest. Decimal money (A-01), UTC (A-02), every order authorized by RiskManager (S-04).

Execution (A-09, A-10): signal at an hourly close, fill at the next open with slippage and half-spread against us,
fee both sides. Stop is assumed first when a bar touches stop and target. A gap through the stop fills at the open.
Whatever is still open is sold at the close of the last bar of the UTC day.
"""
from dataclasses import dataclass, field
from decimal import ROUND_DOWN, Decimal
from math import sqrt
from typing import Callable, Dict, List, Optional

import numpy as np
import pandas as pd

from app.agents.strategy_analyst import RawCandidateSignal
from app.risk.risk_manager import RiskEvaluationResult, RiskManager
from app.strategies.intraday import Features, Rule, find_setups

FEE = Decimal("0.001")
PRICE_PENALTY = Decimal("0.0006")      # 0.05% slippage + 0.01% half-spread, per side


@dataclass(frozen=True)
class Candidate:
    symbol: str
    signal_time: pd.Timestamp
    fill_time: pd.Timestamp
    exit_time: pd.Timestamp
    signal_price: float
    stop: float
    target: float
    raw_entry: float
    raw_exit: float
    reason: str                        # stop | target | day_end | open


@dataclass
class Trade:
    symbol: str
    entry_time: pd.Timestamp
    exit_time: pd.Timestamp
    entry_price: Decimal
    exit_price: Decimal
    qty: Decimal
    fees: Decimal
    net_pnl: Decimal
    gross_pnl: Decimal                 # before fees, slippage and spread
    net_r: float
    reason: str
    risk_token: str
    signal_id: str


@dataclass
class Position:
    """What the RiskManager sees for an open position."""
    symbol: str
    position_size: Decimal
    entry_price: Decimal
    trade: Trade


@dataclass
class AccountState:
    """The account as it stands when a new signal arrives."""
    equity: Decimal
    peak_equity: Decimal
    day_start_equity: Decimal
    day_pnl: Decimal
    open_positions: List[Position]


Authorizer = Callable[[Candidate, RawCandidateSignal, AccountState], RiskEvaluationResult]


@dataclass
class Result:
    initial: Decimal
    final: Decimal
    trades: List[Trade] = field(default_factory=list)
    max_drawdown: Decimal = Decimal(0)
    rejections: Dict[str, int] = field(default_factory=dict)


def _d(x: float) -> Decimal:
    return Decimal(repr(float(x)))


def candidates_for(symbol: str, f: Features, rule: Rule, include_open: bool = False) -> List[Candidate]:
    """
    Resolve each setup to its exit. Setups whose day is not finished yet are left out, unless `include_open`
    (paper trading), where they are valued at the latest close with reason "open".
    """
    df = f.df
    ts = df["timestamp"]
    opens, highs, lows = (df[c].to_numpy(float) for c in ("open", "high", "low"))
    days = f.day.to_numpy()
    n = len(df)
    out: List[Candidate] = []
    for s in find_setups(f, rule):
        i = s.idx + 1
        if i >= n or days[i] != days[s.idx] or opens[i] <= s.stop:
            continue
        end = i
        while end + 1 < n and days[end + 1] == days[i]:
            end += 1
        raw_exit, reason, j = None, "day_end", i
        for j in range(i, end + 1):
            if lows[j] <= s.stop:
                raw_exit, reason = min(s.stop, opens[j]), "stop"
                break
            if highs[j] >= s.target:
                raw_exit, reason = s.target, "target"
                break
        if raw_exit is None:
            unfinished = end == n - 1 and f.hour[end] != 23
            if unfinished and not include_open:
                continue
            raw_exit, j = float(f.close[end]), end
            if unfinished:
                reason = "open"
        out.append(Candidate(symbol, ts.iloc[s.idx], ts.iloc[i], ts.iloc[j], s.price, s.stop, s.target,
                             float(opens[i]), float(raw_exit), reason))
    return out


def run_portfolio(cands: List[Candidate], rule_name: str, initial: Decimal = Decimal("1000"),
                  breaker: bool = True, fee: Decimal = FEE, penalty: Decimal = PRICE_PENALTY,
                  risk_manager: Optional[RiskManager] = None, authorize: Optional[Authorizer] = None,
                  on_close: Optional[Callable[[Trade], None]] = None) -> Result:
    """
    `authorize` lets the Central Brain run the full approval chain; it must end in a RiskManager decision.
    `on_close` is told about each finished trade (not the ones still open).
    """
    rm = risk_manager or RiskManager(max_drawdown_pct=Decimal("0.05") if breaker else Decimal("1"))
    equity = peak = day_start = initial
    day_pnl, current_day = Decimal(0), None
    open_pos: List[Position] = []
    res = Result(initial, initial)

    def settle(before: Optional[pd.Timestamp]) -> None:
        nonlocal equity, peak, day_pnl, day_start, current_day
        done = [p for p in open_pos if before is None or p.trade.exit_time < before]
        for p in sorted(done, key=lambda p: (p.trade.exit_time, p.symbol)):
            day = p.trade.exit_time.floor("D")
            if day != current_day:
                current_day, day_start, day_pnl = day, equity, Decimal(0)
            equity += p.trade.net_pnl
            day_pnl += p.trade.net_pnl
            peak = max(peak, equity)
            res.max_drawdown = max(res.max_drawdown, (peak - equity) / peak)
            res.trades.append(p.trade)
            open_pos.remove(p)
            if on_close and p.trade.reason != "open":
                on_close(p.trade)

    for c in sorted(cands, key=lambda c: (c.fill_time, c.symbol)):
        settle(c.fill_time)
        day = c.fill_time.floor("D")
        if day != current_day:
            current_day, day_start, day_pnl = day, equity, Decimal(0)
        risk = c.signal_price - c.stop
        signal = RawCandidateSignal(
            signal_id=f"{rule_name}:{c.symbol}:{c.signal_time.isoformat()}", timestamp=c.signal_time.isoformat(),
            strategy_id=rule_name, symbol=c.symbol, timeframe="1h", direction="LONG",
            entry_price=c.signal_price, suggested_stop_loss=c.stop, suggested_take_profit=c.target,
            risk_reward_ratio=round((c.target - c.signal_price) / risk, 4), raw_confidence=0.5,
            rationale=rule_name)
        if authorize:
            verdict = authorize(c, signal, AccountState(equity, peak, day_start, day_pnl, list(open_pos)))
        else:
            verdict = rm.evaluate_signal(signal, equity, peak, day_start, day_pnl, open_pos,
                                         c.signal_time.isoformat())
        if not verdict.approved:
            res.rejections[verdict.rejection_code] = res.rejections.get(verdict.rejection_code, 0) + 1
            continue
        entry = _d(c.raw_entry) * (1 + penalty)
        exit_px = _d(c.raw_exit) * (1 - penalty)
        committed = sum((p.position_size * p.entry_price * (1 + fee) for p in open_pos), Decimal(0))
        affordable = max(Decimal(0), equity - committed) / (entry * (1 + fee))
        qty = min(verdict.position_size, affordable).quantize(Decimal("0.00000001"), rounding=ROUND_DOWN)
        if qty <= 0:
            continue
        fees = qty * (entry + exit_px) * fee
        net = qty * (exit_px - entry) - fees
        gross = qty * (_d(c.raw_exit) - _d(c.raw_entry))
        net_r = float(net / (qty * max(entry - _d(c.stop), entry * Decimal("0.001"))))
        trade = Trade(c.symbol, c.fill_time, c.exit_time, entry, exit_px, qty, fees, net, gross, net_r,
                      c.reason, verdict.risk_approval_token, signal.signal_id)
        open_pos.append(Position(c.symbol, qty, entry, trade))
    settle(None)
    res.final = equity
    return res


def stats(res: Result) -> Dict[str, float]:
    t = res.trades
    if not t:
        return {"trades": 0, "net_return_pct": 0.0, "max_drawdown_pct": 0.0, "win_rate_pct": 0.0,
                "profit_factor": 0.0, "avg_net_r": 0.0, "t_stat": 0.0, "gross_pnl": 0.0, "fees": 0.0, "net_pnl": 0.0}
    wins = sum(float(x.net_pnl) for x in t if x.net_pnl > 0)
    losses = -sum(float(x.net_pnl) for x in t if x.net_pnl <= 0)
    daily = pd.Series([x.net_r for x in t], index=[x.exit_time.floor("D") for x in t]).groupby(level=0).sum()
    sd = daily.std()
    return {
        "trades": len(t),
        "net_return_pct": float((res.final / res.initial - 1) * 100),
        "max_drawdown_pct": float(res.max_drawdown * 100),
        "win_rate_pct": 100 * sum(1 for x in t if x.net_pnl > 0) / len(t),
        "profit_factor": wins / losses if losses else 0.0,
        "avg_net_r": float(np.mean([x.net_r for x in t])),
        "t_stat": float(daily.mean() / sd * sqrt(len(daily))) if len(daily) > 1 and sd > 0 else 0.0,
        "gross_pnl": float(sum(x.gross_pnl for x in t)),
        "fees": float(sum(x.fees for x in t)),
        "net_pnl": float(sum(x.net_pnl for x in t)),
    }
