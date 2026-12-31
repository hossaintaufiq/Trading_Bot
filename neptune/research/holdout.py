"""The single holdout evaluation of the frozen selection.

Usage: python -m neptune.research.holdout
"""
import json

from neptune.data.download import LAKE
from neptune.data.panel import load_panel
from neptune.research import backtest, stats, strategy
from neptune.research.periods import HOLDOUT, cut
from neptune.research.select import OUT


def verdict(net, stress, hours: int) -> dict:
    s = stats.summary(net, hours)
    checks = {
        "sharpe_at_least_1": s["sharpe"] >= 1.0,
        "positive_every_year": all(v > 0 for v in s["by_year"].values()),
        "drawdown_within_20pct": s["max_drawdown"] <= 0.20,
        "survives_double_cost": stats.total_return(stress) > 0,
        "bootstrap_90pct": stats.bootstrap_positive(net) >= 0.90,
    }
    return {
        "summary": s,
        "bootstrap_probability": stats.bootstrap_positive(net),
        "double_cost_return": stats.total_return(stress),
        "checks": {k: bool(v) for k, v in checks.items()},
        "passed": bool(all(checks.values())),
    }


def main() -> None:
    target = OUT / "holdout.json"
    if target.exists():
        raise SystemExit("holdout already evaluated; the protocol allows one look")
    spec = strategy.Spec(**json.loads((OUT / "selection.json").read_text()))
    p = load_panel(LAKE, spec.hours)
    base = strategy.evaluate(p, spec)
    stress = strategy.evaluate(p, spec, cost=2 * backtest.COST_PER_SIDE)
    out = verdict(cut(base.net, HOLDOUT), cut(stress.net, HOLDOUT), spec.hours)
    out["components"] = {
        k: float(cut(getattr(base, k), HOLDOUT).sum()) for k in ("gross", "funding", "cost")
    }
    out["daily_net"] = {str(i): round(float(v), 6) for i, v in cut(base.net, HOLDOUT).items()}
    target.write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "daily_net"}, indent=1))


if __name__ == "__main__":
    main()
