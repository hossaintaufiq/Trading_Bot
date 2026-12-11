"""
Execution Manager (`execution_manager`): turns an AUTHORIZED signal into a simulated fill. Paper only (S-01).

Records every execution assumption: price used, fee rate, slippage, time (A-10). Refuses orders whose risk
token does not verify (S-04). The verification result is handed in by the Central Brain (A-06).
"""
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.agents.base_agent import BaseAgent


class ExecutionManagerInput(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    signal_id: str
    symbol: str
    quantity: Decimal
    risk_token: Optional[str]
    token_verified: bool
    market_price: Decimal                # next hourly open
    fill_time: str
    fee_rate: Decimal
    slippage_rate: Decimal


class ExecutionManagerOutput(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    status: str                          # FILLED | REJECTED
    order_id: Optional[str] = None
    fill_price: Optional[Decimal] = None
    fee: Optional[Decimal] = None
    market_price: Decimal
    fee_rate: Decimal
    slippage_rate: Decimal
    fill_time: str
    reason: str


class ExecutionManagerAgent(BaseAgent[ExecutionManagerInput, ExecutionManagerOutput]):
    agent_id = "execution_manager"
    agent_name = "Execution Manager"

    async def execute(self, input_data: ExecutionManagerInput) -> ExecutionManagerOutput:
        d = input_data
        common = dict(market_price=d.market_price, fee_rate=d.fee_rate,
                      slippage_rate=d.slippage_rate, fill_time=d.fill_time)
        if not d.risk_token or not d.token_verified:
            return ExecutionManagerOutput(status="REJECTED", reason="No valid risk authorization token.", **common)
        if d.quantity <= 0:
            return ExecutionManagerOutput(status="REJECTED", reason="Quantity is not positive.", **common)
        price = d.market_price * (1 + d.slippage_rate)
        return ExecutionManagerOutput(
            status="FILLED", order_id=f"paper:{d.signal_id}", fill_price=price,
            fee=d.quantity * price * d.fee_rate,
            reason="Simulated market buy at the next hourly open plus slippage.", **common)
