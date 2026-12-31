"""Amendment 1: sixteen declared construction variants, development data only.

Usage: python -m neptune.research.construction
"""
import itertools
import json

from neptune.data.download import LAKE
from neptune.data.panel import load_panel
from neptune.research import strategy
from neptune.research.periods import DEV_END
from neptune.research.select import OUT, score

SIGNALS = ({"carry_7d": 1}, {"carry_7d": 1, "momentum_30d": 1})


def variants() -> list[strategy.Spec]:
    return [strategy.Spec(signals=s, beta_neutral=b, inverse_vol=v, universe=u)
            for s, b, v, u in itertools.product(SIGNALS, (False, True), (False, True), (60, 100))]


def weakest(row: dict) -> float:
    return min(row["design"]["sharpe"], row["validation"]["sharpe"])


def main() -> None:
    p = load_panel(LAKE, 24).until(DEV_END)
    table = []
    for spec in variants():
        row = {"spec": spec.to_dict(), **score(strategy.evaluate(p, spec), 24)}
        table.append(row)
        print(f"{'+'.join(spec.signals):24} beta={spec.beta_neutral:d} ivol={spec.inverse_vol:d} "
              f"n={spec.universe:3} design {row['design']['sharpe']:5} valid {row['validation']['sharpe']:5} "
              f"dd {row['design']['max_drawdown']:.2f}/{row['validation']['max_drawdown']:.2f}", flush=True)
    best = max(table, key=weakest)
    (OUT / "construction.json").write_text(json.dumps(table, indent=1))
    (OUT / "selection.json").write_text(json.dumps(best["spec"], indent=1))
    print("selected", best["spec"])


if __name__ == "__main__":
    main()
