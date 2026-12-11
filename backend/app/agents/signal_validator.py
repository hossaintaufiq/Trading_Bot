"""
Signal Validator (`signal_validator`): integrity checks on a raw signal before it costs any risk budget.

All rules must pass. Analyst opinions are NOT gates here: the traded rule was backtested without them, so
using them to veto trades would change the strategy without evidence (A-08).
"""
from typing import List, Optional

from pydantic import BaseModel

from app.agents.base_agent import BaseAgent
from app.agents.strategy_analyst import RawCandidateSignal

MIN_REWARD_RISK = 1.5


class SignalValidatorInput(BaseModel):
    signal: RawCandidateSignal
    last_closed_candle_time: str        # ISO 8601, open time of the newest candle the signal was built from
    history_candles: int
    required_history: int = 21 * 24


class SignalValidatorOutput(BaseModel):
    signal_id: str
    is_valid: bool
    rules_passed: List[str]
    rules_failed: List[str]
    rejection_reason: Optional[str] = None


class SignalValidatorAgent(BaseAgent[SignalValidatorInput, SignalValidatorOutput]):
    agent_id = "signal_validator"
    agent_name = "Signal Validator"

    async def execute(self, input_data: SignalValidatorInput) -> SignalValidatorOutput:
        s = input_data.signal
        risk = s.entry_price - s.suggested_stop_loss
        reward = s.suggested_take_profit - s.entry_price
        rules = {
            "LONG_ONLY": s.direction == "LONG",
            "STOP_BELOW_ENTRY": 0 < s.suggested_stop_loss < s.entry_price,
            "MIN_REWARD_RISK": risk > 0 and reward / risk >= MIN_REWARD_RISK - 1e-9,
            "BUILT_ON_LATEST_CLOSED_CANDLE": input_data.last_closed_candle_time == s.timestamp,
            "SUFFICIENT_HISTORY": input_data.history_candles >= input_data.required_history,
        }
        failed = [name for name, ok in rules.items() if not ok]
        return SignalValidatorOutput(
            signal_id=s.signal_id,
            is_valid=not failed,
            rules_passed=[name for name, ok in rules.items() if ok],
            rules_failed=failed,
            rejection_reason=", ".join(failed) or None,
        )
