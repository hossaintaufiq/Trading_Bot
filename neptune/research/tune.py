"""Amendment 2: models and smoothing over the whole sample. Post-holdout, not evidence.

Usage: python -m neptune.research.tune
"""
import json

import pandas as pd

from neptune.data.download import LAKE
from neptune.data.panel import load_panel
from neptune.research import backtest, ml, portfolio, stats, strategy
from neptune.research.periods import DESIGN, HOLDOUT, VALIDATION, cut
from neptune.research.ridge import walk_forward as ridge
from neptune.research.select import OUT
from neptune.research.universe import tradable

PERIODS = {"design": DESIGN, "validation": VALIDATION, "test_2025_26": HOLDOUT}


def smooth(w: pd.DataFrame, days: int) -> pd.DataFrame:
    """Trade towards new targets gradually, which lowers turnover."""
    if not days:
        return w
    s = w.ewm(halflife=days, adjust=False).mean()
    gross = s.abs().sum(axis=1)
    return s.div(gross.where(gross > 0), axis=0).clip(-portfolio.MAX_WEIGHT, portfolio.MAX_WEIGHT).fillna(0.0)


def main() -> None:
    p = load_panel(LAKE, 24)
    spec = strategy.Spec(**json.loads((OUT / "selection.json").read_text()))
    mask, fwd = tradable(p, 60), p.forward_returns()
    bases = {"frozen_rule": strategy.raw_weights(p, spec),
             "ridge": portfolio.neutral_weights(ridge(p, mask), mask)}
    for kind in ml.MODELS:
        bases[kind] = portfolio.neutral_weights(ml.walk_forward(p, mask, kind), mask)
        print("trained", kind, flush=True)

    table = []
    for name, base in bases.items():
        for days in (0, 3, 7):
            res = backtest.run(backtest.vol_target(smooth(base, days), fwd, p.funding), fwd, p.funding)
            row = {"model": name, "smoothing": days}
            for label, period in PERIODS.items():
                net = cut(res.net, period)
                row[label] = {"sharpe": round(stats.sharpe(net), 2), "return": round(stats.total_return(net), 4),
                              "max_drawdown": round(stats.max_drawdown(net), 4)}
            table.append(row)
            print(f"{name:12} smooth {days}: " + "  ".join(
                f"{k} {row[k]['sharpe']:5} ({row[k]['return']:+.0%})" for k in PERIODS), flush=True)

    honest = max(table, key=lambda r: min(r["design"]["sharpe"], r["validation"]["sharpe"]))
    hindsight = max(table, key=lambda r: r["test_2025_26"]["sharpe"])
    (OUT / "tune.json").write_text(json.dumps({"table": table, "honest": honest, "hindsight": hindsight}, indent=1))
    print("HONEST   ", json.dumps(honest), "\nHINDSIGHT", json.dumps(hindsight))


if __name__ == "__main__":
    main()
