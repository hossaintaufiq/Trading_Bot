"""
Central Brain: the only thing that talks to agents (A-06). It drives each signal through the state machine in
AGENTS.md and records every transition.

OBSERVING -> ANALYZING -> SIGNAL_DETECTED -> VALIDATING -> (REJECTED) | SIMULATING -> RISK_REVIEW
-> (REJECTED) | APPROVED -> PAPER_ORDER_CREATED -> POSITION_MONITORING -> CLOSED -> AUDITED

Analyst and simulation results are recorded as context. Only the Signal Validator, the Risk Manager and the
Execution Manager can stop a trade.
"""
import asyncio
from decimal import Decimal
from typing import Any, Dict, List

import pandas as pd

from app.agents.execution_manager import ExecutionManagerAgent, ExecutionManagerInput
from app.agents.performance_auditor import PerformanceAuditorAgent, PerformanceAuditorInput
from app.agents.signal_validator import SignalValidatorAgent, SignalValidatorInput
from app.agents.strategy_analyst import RawCandidateSignal
from app.brain.analysis import gather_analysis, simulate
from app.database.decision_log import IDecisionLog
from app.risk.risk_manager import RiskEvaluationResult, RiskManager
from app.simulation.intraday_backtest import FEE, PRICE_PENALTY, AccountState, Candidate, Trade

TRANSITIONS = {
    "OBSERVING": {"ANALYZING"},
    "ANALYZING": {"SIGNAL_DETECTED"},
    "SIGNAL_DETECTED": {"VALIDATING"},
    "VALIDATING": {"REJECTED", "SIMULATING"},
    "SIMULATING": {"RISK_REVIEW"},
    "RISK_REVIEW": {"REJECTED", "APPROVED"},
    "APPROVED": {"REJECTED", "PAPER_ORDER_CREATED"},
    "PAPER_ORDER_CREATED": {"POSITION_MONITORING"},
    "POSITION_MONITORING": {"CLOSED"},
    "CLOSED": {"AUDITED"},
}


class CentralBrain:
    def __init__(self, frames: Dict[str, pd.DataFrame], risk_manager: RiskManager, log: IDecisionLog,
                 starting_equity: Decimal = Decimal("1000")) -> None:
        self.frames = frames
        self.risk_manager = risk_manager
        self.log = log
        self.starting_equity = starting_equity
        self.states: Dict[str, str] = {}
        self.closed_pnl: List[Decimal] = []
        self.audit: Dict[str, Any] = {}
        self.validator = SignalValidatorAgent()
        self.executor = ExecutionManagerAgent()
        self.auditor = PerformanceAuditorAgent()

    def _move(self, signal_id: str, to_state: str, reason: str, timestamp: str, outputs: Any = None) -> None:
        current = self.states.get(signal_id, "OBSERVING")
        if to_state not in TRANSITIONS.get(current, set()):
            raise RuntimeError(f"illegal transition {current} -> {to_state} for {signal_id}")
        self.states[signal_id] = to_state
        self.log.record(f"{signal_id}>{to_state}", signal_id, current, to_state, reason, outputs or {}, timestamp)

    async def _ask(self, agent, payload):
        result = await agent.run(payload)
        if not result.success:
            raise RuntimeError(f"{agent.agent_id} failed: {result.error_type}: {result.error_message}")
        return result.output

    def authorize(self, candidate: Candidate, signal: RawCandidateSignal,
                  account: AccountState) -> RiskEvaluationResult:
        """Run one signal through analysis, validation, simulation, risk review and paper execution."""
        return asyncio.run(self._authorize(candidate, signal, account))

    async def _authorize(self, c: Candidate, signal: RawCandidateSignal,
                         account: AccountState) -> RiskEvaluationResult:
        sid, at = signal.signal_id, signal.timestamp
        # Only candles up to and including the signal candle: nothing from the future (S-05).
        df = self.frames[c.symbol]
        history = df[df["timestamp"] <= c.signal_time]

        self._move(sid, "ANALYZING", f"Analysts reviewing {c.symbol}", at)
        analysis = await gather_analysis(c.symbol, history)
        self._move(sid, "SIGNAL_DETECTED", signal.rationale, at, analysis)

        self._move(sid, "VALIDATING", "Checking signal integrity", at)
        verdict = await self._ask(self.validator, SignalValidatorInput(
            signal=signal, history_candles=len(history),
            last_closed_candle_time=history["timestamp"].iloc[-1].isoformat() if len(history) else ""))
        if not verdict.is_valid:
            self._move(sid, "REJECTED", f"Validator: {verdict.rejection_reason}", at, verdict.model_dump())
            return RiskEvaluationResult(approved=False, rejection_code="SIGNAL_INVALID",
                                        rejection_reason=verdict.rejection_reason)

        self._move(sid, "SIMULATING", "Replaying past sessions from this entry", at, verdict.model_dump())
        simulation = simulate(history, c.signal_time, c.signal_price, c.stop, c.target)
        self._move(sid, "RISK_REVIEW", "Asking the Risk Manager", at, {"simulation": simulation})

        risk = self.risk_manager.evaluate_signal(
            signal, account.equity, account.peak_equity, account.day_start_equity, account.day_pnl,
            account.open_positions, at)
        if not risk.approved:
            self._move(sid, "REJECTED", f"Risk Manager: {risk.rejection_reason}", at)
            return risk
        self._move(sid, "APPROVED", f"Risk Manager approved {risk.position_size} units", at,
                   {"checks": risk.evaluated_checks})

        verified, why = self.risk_manager.verify_risk_token(
            risk.risk_approval_token, sid, signal.symbol, signal.direction, risk.position_size,
            Decimal(str(signal.entry_price)), Decimal(str(signal.suggested_stop_loss)), at)
        order = await self._ask(self.executor, ExecutionManagerInput(
            signal_id=sid, symbol=c.symbol, quantity=risk.position_size, risk_token=risk.risk_approval_token,
            token_verified=verified, market_price=Decimal(str(c.raw_entry)), fill_time=c.fill_time.isoformat(),
            fee_rate=FEE, slippage_rate=PRICE_PENALTY))
        if order.status != "FILLED":
            self._move(sid, "REJECTED", f"Execution: {order.reason} ({why})", at)
            return RiskEvaluationResult(approved=False, rejection_code="EXECUTION_REJECTED",
                                        rejection_reason=order.reason)
        filled_at = c.fill_time.isoformat()
        self._move(sid, "PAPER_ORDER_CREATED", order.reason, filled_at, order.model_dump(mode="json"))
        self._move(sid, "POSITION_MONITORING", f"Watching stop {c.stop:.6g} and target {c.target:.6g}", filled_at)
        return risk

    def on_close(self, trade: Trade) -> None:
        """Called once per finished paper trade."""
        at = trade.exit_time.isoformat()
        self._move(trade.signal_id, "CLOSED", f"Closed by {trade.reason}: {trade.net_pnl:+.2f} USDT", at,
                   {"exit_price": str(trade.exit_price), "fees": str(trade.fees)})
        self.closed_pnl.append(trade.net_pnl)
        report = asyncio.run(self._ask(self.auditor, PerformanceAuditorInput(
            starting_equity=self.starting_equity, closed_net_pnl=self.closed_pnl)))
        self.audit = report.model_dump()
        self._move(trade.signal_id, "AUDITED", report.explanation, at, self.audit)
