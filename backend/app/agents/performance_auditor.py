"""Performance Auditor (`performance_auditor`): metrics over closed paper trades, and a plain health verdict."""
from decimal import Decimal
from typing import List

from pydantic import BaseModel, ConfigDict

from app.agents.base_agent import BaseAgent

MIN_SAMPLE = 30                          # fewer closed trades than this says nothing about an edge


class PerformanceAuditorInput(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    starting_equity: Decimal
    closed_net_pnl: List[Decimal]        # in the order the trades closed


class PerformanceAuditorOutput(BaseModel):
    trades: int
    win_rate_pct: float
    profit_factor: float
    net_pnl: float
    max_drawdown_pct: float
    health: str                          # INSUFFICIENT_SAMPLE | LOSING | PROFITABLE_SO_FAR
    explanation: str


class PerformanceAuditorAgent(BaseAgent[PerformanceAuditorInput, PerformanceAuditorOutput]):
    agent_id = "performance_auditor"
    agent_name = "Performance Auditor"

    async def execute(self, input_data: PerformanceAuditorInput) -> PerformanceAuditorOutput:
        pnl = input_data.closed_net_pnl
        equity = peak = input_data.starting_equity
        drawdown = Decimal(0)
        for p in pnl:
            equity += p
            peak = max(peak, equity)
            drawdown = max(drawdown, (peak - equity) / peak)
        wins = sum((p for p in pnl if p > 0), Decimal(0))
        losses = -sum((p for p in pnl if p <= 0), Decimal(0))
        net = wins - losses
        if len(pnl) < MIN_SAMPLE:
            health = "INSUFFICIENT_SAMPLE"
            text = f"{len(pnl)} closed trades; at least {MIN_SAMPLE} are needed before judging."
        elif net <= 0:
            health, text = "LOSING", f"Lost money over {len(pnl)} closed trades."
        else:
            health = "PROFITABLE_SO_FAR"
            text = f"Positive over {len(pnl)} closed trades. This can still be luck."
        return PerformanceAuditorOutput(
            trades=len(pnl),
            win_rate_pct=100 * sum(1 for p in pnl if p > 0) / len(pnl) if pnl else 0.0,
            profit_factor=float(wins / losses) if losses else 0.0,
            net_pnl=float(net), max_drawdown_pct=float(drawdown * 100), health=health, explanation=text)
