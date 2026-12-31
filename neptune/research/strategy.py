"""A strategy specification and how it becomes weights. Shared by research and live."""
from dataclasses import asdict, dataclass

import pandas as pd

from neptune.data.panel import Panel
from neptune.research import backtest, portfolio, signals
from neptune.research.ridge import walk_forward
from neptune.research.universe import tradable


@dataclass(frozen=True)
class Spec:
    signals: dict[str, int]  # name -> sign (+1 or -1)
    model: str = "blend"  # "blend" or "ridge"
    hours: int = 24
    universe: int = 60
    target_vol: float = 0.15
    beta_neutral: bool = False
    inverse_vol: bool = False

    def to_dict(self) -> dict:
        return asdict(self)


def signal_weights(p: Panel, mask: pd.DataFrame, name: str, sign: int) -> pd.DataFrame:
    return portfolio.neutral_weights(sign * signals.CANDIDATES[name](p), mask)


def raw_weights(p: Panel, spec: Spec) -> pd.DataFrame:
    """Unit-gross weights before volatility targeting."""
    mask = tradable(p, spec.universe)
    if spec.model == "ridge":
        return portfolio.neutral_weights(walk_forward(p, mask), mask)
    parts = [signal_weights(p, mask, n, s) for n, s in spec.signals.items()]
    if not parts:
        return pd.DataFrame(0.0, index=p.index, columns=p.close.columns)
    return _shape(p, mask, portfolio.blend(parts), spec)


def _shape(p: Panel, mask: pd.DataFrame, w: pd.DataFrame, spec: Spec) -> pd.DataFrame:
    returns = p.close.pct_change(fill_method=None)
    per_day = 24 // p.hours
    if spec.inverse_vol:
        w = portfolio.inverse_vol(w, returns, 30 * per_day)
    if spec.beta_neutral:
        w = portfolio.beta_neutral(w, returns, mask, 60 * per_day)
    return w


def target_weights(p: Panel, spec: Spec) -> pd.DataFrame:
    return backtest.vol_target(raw_weights(p, spec), p.forward_returns(), p.funding, p.hours, spec.target_vol)


def evaluate(p: Panel, spec: Spec, cost: float = backtest.COST_PER_SIDE) -> backtest.Result:
    return backtest.run(target_weights(p, spec), p.forward_returns(), p.funding, cost)
