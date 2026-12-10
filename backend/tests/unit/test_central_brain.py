"""Central Brain: full audit trail, rejects bad signals, cannot execute without the Risk Manager."""
from decimal import Decimal

import pytest

from app.agents.execution_manager import ExecutionManagerAgent, ExecutionManagerInput
from app.agents.performance_auditor import PerformanceAuditorAgent, PerformanceAuditorInput
from app.brain.central_brain import CentralBrain
from app.database.decision_log import InMemoryDecisionLog, SqliteDecisionLog
from app.risk.risk_manager import RiskManager
from app.simulation.intraday_backtest import candidates_for, run_portfolio
from app.strategies.intraday import Features, Rule
from tests.unit.test_intraday_backtest import make_df

RULE = Rule("breakout", {"k": 0.3, "trend": 0, "stop": 1.0}, 3.0)
FULL_PATH = ["ANALYZING", "SIGNAL_DETECTED", "VALIDATING", "SIMULATING", "RISK_REVIEW", "APPROVED",
             "PAPER_ORDER_CREATED", "POSITION_MONITORING", "CLOSED", "AUDITED"]


def run(log, skip: int = 30, count: int = 1):
    df = make_df()
    cands = candidates_for("BTCUSDT", Features(df), RULE)
    late = [c for c in cands if (c.signal_time - df["timestamp"].iloc[0]).days >= skip][:count]
    rm = RiskManager()
    brain = CentralBrain({"BTCUSDT": df}, rm, log)
    res = run_portfolio(late, RULE.name, risk_manager=rm, authorize=brain.authorize, on_close=brain.on_close)
    return brain, res


def states(log):
    return [r["to_state"] for r in reversed(log.recent(500))]


def test_approved_trade_is_traceable_end_to_end():
    log = InMemoryDecisionLog()
    brain, res = run(log)
    assert len(res.trades) == 1
    assert states(log) == FULL_PATH
    assert brain.audit["trades"] == 1 and brain.audit["health"] == "INSUFFICIENT_SAMPLE"


def test_signal_without_enough_history_is_rejected_and_not_traded():
    log = InMemoryDecisionLog()
    _, res = run(log, skip=2)
    assert res.trades == []
    assert states(log)[-1] == "REJECTED"
    assert res.rejections == {"SIGNAL_INVALID": 1}


def test_brain_does_not_change_results_for_valid_signals():
    df = make_df()
    cands = [c for c in candidates_for("BTCUSDT", Features(df), RULE)
             if (c.signal_time - df["timestamp"].iloc[0]).days >= 30]
    plain = run_portfolio(cands, RULE.name)
    _, with_brain = run(InMemoryDecisionLog(), count=len(cands))
    assert with_brain.final == plain.final


def test_sqlite_log_does_not_duplicate_on_replay(tmp_path):
    log = SqliteDecisionLog(tmp_path / "d.db")
    run(log)
    run(log)
    assert states(log) == FULL_PATH


def test_illegal_transition_raises():
    brain, _ = run(InMemoryDecisionLog())
    with pytest.raises(RuntimeError):
        brain._move("new", "APPROVED", "skip the checks", "2024-01-01T00:00:00+00:00")


async def test_execution_refuses_unverified_token():
    out = (await ExecutionManagerAgent().run(ExecutionManagerInput(
        signal_id="s", symbol="BTCUSDT", quantity=Decimal(1), risk_token="rat_v1_fake", token_verified=False,
        market_price=Decimal(100), fill_time="t", fee_rate=Decimal("0.001"), slippage_rate=Decimal("0.0006")))).output
    assert out.status == "REJECTED"


async def test_auditor_flags_losses_with_enough_trades():
    out = (await PerformanceAuditorAgent().run(PerformanceAuditorInput(
        starting_equity=Decimal(1000), closed_net_pnl=[Decimal(-1)] * 30))).output
    assert out.health == "LOSING" and out.max_drawdown_pct == pytest.approx(3.0)
