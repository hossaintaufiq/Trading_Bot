"""Paper day-trading status. Data is refreshed in the background; the request handler only reads memory."""
import asyncio
import logging
from typing import Any, Dict

import pandas as pd
from fastapi import APIRouter

from app.data.market.intraday_history import SYMBOLS, fetch_hourly
from app.database.decision_log import SqliteDecisionLog
from app.simulation.paper_day_trader import FORWARD_START, HISTORY_DAYS, build_snapshot

log = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/day-trading", tags=["Day Trading"])
REFRESH_SECONDS = 120

_frames: Dict[str, pd.DataFrame] = {}
_snapshot: Dict[str, Any] = {"status": "loading"}


def refresh() -> Dict[str, Any]:
    """Pull new closed hourly candles and rebuild the snapshot."""
    for symbol in SYMBOLS:
        old = _frames.get(symbol)
        since = FORWARD_START - pd.Timedelta(days=HISTORY_DAYS) if old is None else old["timestamp"].iloc[-1]
        new = fetch_hourly(symbol, since)
        merged = new if old is None else pd.concat([old, new])
        _frames[symbol] = merged.drop_duplicates("timestamp", keep="last").reset_index(drop=True)
    return build_snapshot(_frames, pd.Timestamp.now(tz="UTC"), log=SqliteDecisionLog())


async def refresh_forever() -> None:
    global _snapshot
    while True:
        try:
            _snapshot = await asyncio.to_thread(refresh)
        except Exception as exc:  # keep serving the last good data, and say that it is old
            log.exception("day-trading refresh failed")
            if _snapshot.get("status") == "ok":
                _snapshot = {**_snapshot, "stale": True}
            else:
                _snapshot = {"status": "error", "detail": type(exc).__name__}
        await asyncio.sleep(REFRESH_SECONDS)


@router.get("")
async def day_trading_status() -> Dict[str, Any]:
    return _snapshot
