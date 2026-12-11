"""Context the Central Brain collects about a signal: analyst opinions and a bootstrap simulation."""
from typing import Any, Dict

import pandas as pd

from app.agents.market_scanner import MarketScannerAgent, MarketScannerInput
from app.agents.momentum_analyst import MomentumAnalystAgent, MomentumAnalystInput
from app.agents.news_analyst import NewsAnalystAgent, NewsAnalystInput
from app.agents.trend_analyst import TrendAnalystAgent, TrendAnalystInput
from app.agents.volume_analyst import VolumeAnalystAgent, VolumeAnalystInput
from app.data.market.validator import ValidatedCandle
from app.simulation.time_machine import run_time_machine, session_matrix

ANALYSIS_CANDLES = 250


async def gather_analysis(symbol: str, history: pd.DataFrame) -> Dict[str, Any]:
    """`history`: closed hourly candles ending at the signal candle."""
    if history.empty:
        return {}
    candles = [
        ValidatedCandle(symbol=symbol, timeframe="1h", timestamp=r.timestamp.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                        open=r.open, high=r.high, low=r.low, close=r.close, volume=r.volume)
        for r in history.tail(ANALYSIS_CANDLES).itertuples()
    ]
    at = candles[-1].timestamp
    common = dict(timestamp=at, symbol=symbol, timeframe="1h", candles=candles)
    calls = {
        "market_scanner": (MarketScannerAgent(), MarketScannerInput(
            timestamp=at, symbols=[symbol], timeframe="1h", candles_by_symbol={symbol: candles})),
        "trend_analyst": (TrendAnalystAgent(), TrendAnalystInput(**common)),
        "momentum_analyst": (MomentumAnalystAgent(), MomentumAnalystInput(**common)),
        "volume_analyst": (VolumeAnalystAgent(), VolumeAnalystInput(**common)),
        "news_analyst": (NewsAnalystAgent(), NewsAnalystInput(timestamp=history["timestamp"].iloc[-1])),
    }
    out: Dict[str, Any] = {}
    for name, (agent, payload) in calls.items():
        result = await agent.run(payload)
        out[name] = result.output.explanation if result.success else f"unavailable: {result.error_type}"
    return out


def simulate(history: pd.DataFrame, signal_time: pd.Timestamp, entry: float, stop: float,
             target: float) -> Dict[str, Any]:
    """How often past sessions would have hit target or stop from here. Uses only days before the signal day."""
    sessions = session_matrix(history, 24, before=signal_time)
    k_fill = signal_time.hour + 1
    if sessions.n_sessions < 10 or k_fill >= 24:
        return {"available": False, "reason": "not enough past sessions"}
    r = run_time_machine(sessions, k_fill, entry, stop, target, n_paths=1000, seed=19)
    return {"available": True, "paths": r.n_paths, "past_sessions": r.n_sessions,
            "p_target": r.p_target, "p_stop": r.p_stop, "p_end_of_day": r.p_open}
