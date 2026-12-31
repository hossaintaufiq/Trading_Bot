"""Time Machine: many possible futures for one trade, resampled from its own past.

This shows the spread of outcomes, not a forecast of direction. By default the
average past move is removed, so a coin that happened to rise is not assumed to
keep rising.
"""
import numpy as np

from neptune.research.backtest import COST_PER_SIDE

PATHS = 10_000
BLOCK = 24  # hours resampled together, which keeps volatility clustering


def simulate(closes, hours: int, paths: int = PATHS, block: int = BLOCK, seed: int = 7,
             keep_drift: bool = False) -> np.ndarray:
    """(paths x hours+1) price multiples starting at 1.0, using only the given history."""
    closes = np.asarray(closes, dtype=float)
    moves = np.diff(np.log(closes[closes > 0]))
    if len(moves) < block * 7:
        raise ValueError("not enough price history to simulate")
    if not keep_drift:
        moves = moves - moves.mean()
    rng = np.random.default_rng(seed)
    count = int(np.ceil(hours / block))
    starts = rng.integers(0, len(moves) - block + 1, size=(paths, count))
    picked = moves[starts[:, :, None] + np.arange(block)].reshape(paths, -1)[:, :hours]
    return np.exp(np.hstack([np.zeros((paths, 1)), np.cumsum(picked, axis=1)]))


def trade_report(closes, side: str, hours: int, stake: float, paths: int = PATHS, sample: int = 40,
                 bins: int = 41) -> dict:
    """Outcomes in money for a long or short of `stake`, after entry and exit costs."""
    multiples = simulate(closes, hours, paths)
    direction = 1 if side == "long" else -1
    cost = stake * COST_PER_SIDE * (1 + multiples)
    pnl = direction * (multiples - 1) * stake - cost
    final = pnl[:, -1]
    percentiles = {f"p{q}": np.percentile(pnl, q, axis=0).round(4).tolist() for q in (5, 25, 50, 75, 95)}
    counts, edges = np.histogram(final, bins=bins)
    return {
        "paths": paths,
        "hours": hours,
        "side": side,
        "stake": stake,
        "price_now": float(closes[-1]),
        "percentiles": percentiles,
        "samples": pnl[:sample].round(4).tolist(),
        "histogram": {"edges": edges.round(4).tolist(), "counts": counts.tolist()},
        "chance_of_profit": float((final > 0).mean()),
        "average": float(final.mean()),
        "worst_5pct": float(np.percentile(final, 5)),
        "best_5pct": float(np.percentile(final, 95)),
    }
