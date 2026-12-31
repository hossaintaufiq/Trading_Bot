"""Vectorised portfolio backtest with costs, funding and weight drift."""
from dataclasses import dataclass

import numpy as np
import pandas as pd

TAKER_FEE = 0.0005
SLIPPAGE = 0.0005
COST_PER_SIDE = TAKER_FEE + SLIPPAGE


@dataclass
class Result:
    net: pd.Series  # per-period return on equity
    gross: pd.Series  # price return only
    funding: pd.Series
    cost: pd.Series
    turnover: pd.Series
    weights: pd.DataFrame


def run(weights: pd.DataFrame, fwd: pd.DataFrame, funding: pd.DataFrame, cost: float = COST_PER_SIDE) -> Result:
    """`weights[t]` is held from fill t to fill t+1."""
    w = weights.where(fwd.notna(), 0.0).to_numpy(dtype=float)
    r = np.nan_to_num(fwd.to_numpy(dtype=float))
    f = np.nan_to_num(funding.to_numpy(dtype=float))
    n = len(w)
    gross, fund, fee, turn = (np.zeros(n) for _ in range(4))
    held = np.zeros(w.shape[1])
    for t in range(n):
        turn[t] = np.abs(w[t] - held).sum()
        fee[t] = turn[t] * cost
        gross[t] = w[t] @ r[t]
        fund[t] = -(w[t] @ f[t])
        # Positions drift with price before the next rebalance.
        held = w[t] * (1 + r[t]) / max(1 + gross[t] + fund[t] - fee[t], 1e-9)
    idx = weights.index
    net = gross + fund - fee
    series = lambda a, name: pd.Series(a, index=idx, name=name)  # noqa: E731
    return Result(series(net, "net"), series(gross, "gross"), series(fund, "funding"), series(fee, "cost"),
                  series(turn, "turnover"), pd.DataFrame(w, index=idx, columns=weights.columns))


def vol_target(weights: pd.DataFrame, fwd: pd.DataFrame, funding: pd.DataFrame, hours: int = 24,
               target: float = 0.15, cap: float = 2.0, days: int = 30) -> pd.DataFrame:
    """Scale gross exposure to a target volatility using only returns already realised."""
    per_year = 365 * 24 / hours
    pnl = run(weights, fwd, funding).net
    n = days * 24 // hours
    vol = pnl.rolling(n, min_periods=n // 2).std() * np.sqrt(per_year)
    # The return labelled t-1 ends at fill t, after the decision; lag two bars.
    scale = (target / vol.shift(2)).clip(upper=cap).fillna(0.0)
    scale = scale.where(np.isfinite(scale), 0.0)
    return weights.mul(scale, axis=0)
