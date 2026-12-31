"""Conditions that must all hold before an order may use real money."""
import json
import os
from datetime import datetime, timedelta
from pathlib import Path

from neptune.live.store import Store
from neptune.research.stats import sharpe

RESULTS = Path(__file__).resolve().parents[2] / "docs" / "v2" / "results"
ENABLE_VAR = "NEPTUNE_ENABLE_LIVE"
ENABLE_VALUE = "yes-real-money"
MIN_PAPER_DAYS = 60


def paper_record(store: Store) -> tuple[int, float]:
    """(days spanned, annualised Sharpe of daily equity changes)."""
    curve = store.equity_curve()
    if len(curve) < 2:
        return 0, 0.0
    import pandas as pd

    s = pd.Series([float(e) for _, e in curve], index=pd.to_datetime([t for t, _ in curve], utc=True, format="ISO8601"))
    daily = s.resample("1D").last().dropna()
    return (daily.index[-1] - daily.index[0]) // timedelta(days=1), sharpe(daily.pct_change().dropna())


def blockers(paper: Store, results: Path = RESULTS, env: dict | None = None) -> list[str]:
    """Empty list means live trading is allowed."""
    env = os.environ if env is None else env
    out = []
    holdout = results / "holdout.json"
    if not holdout.exists() or not json.loads(holdout.read_text()).get("passed"):
        out.append("the strategy has not passed its holdout test")
    days, ratio = paper_record(paper)
    if days < MIN_PAPER_DAYS:
        out.append(f"paper record is {days} days; {MIN_PAPER_DAYS} are required")
    elif ratio <= 0:
        out.append(f"paper Sharpe is {ratio:.2f}; it must be above zero")
    if env.get(ENABLE_VAR) != ENABLE_VALUE:
        out.append(f"{ENABLE_VAR} is not set to {ENABLE_VALUE}")
    return out
