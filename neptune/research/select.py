"""Design and validation study. Never sees data after 2024.

Usage: python -m neptune.research.select
Writes docs/v2/results/signals.json and selection.json.
"""
import json
from pathlib import Path

from neptune.data.download import LAKE
from neptune.data.panel import Panel, load_panel
from neptune.research import backtest, signals, stats, strategy
from neptune.research.periods import DESIGN, DEV_END, VALIDATION, cut
from neptune.research.universe import tradable

OUT = Path(__file__).resolve().parents[2] / "docs" / "v2" / "results"
BAR = 0.5


def score(res: backtest.Result, hours: int) -> dict:
    out = {}
    for name, period in (("design", DESIGN), ("validation", VALIDATION)):
        net, gross = cut(res.net, period), cut(res.gross, period)
        out[name] = {
            "sharpe": round(stats.sharpe(net, hours), 2),
            "gross_sharpe": round(stats.sharpe(gross, hours), 2),
            "return": round(stats.total_return(net), 4),
            "max_drawdown": round(stats.max_drawdown(net), 4),
            "turnover": round(float(cut(res.turnover, period).mean()), 3),
        }
    return out


def screen(p: Panel, universe: int = 60) -> dict:
    """Each candidate alone. The sign is chosen on design data only."""
    mask = tradable(p, universe)
    fwd = p.forward_returns()
    table = {}
    for name in signals.CANDIDATES:
        runs = {s: backtest.run(strategy.signal_weights(p, mask, name, s), fwd, p.funding) for s in (1, -1)}
        sign = max(runs, key=lambda s: stats.sharpe(cut(runs[s].net, DESIGN), p.hours))
        row = {"sign": sign, **score(runs[sign], p.hours)}
        row["accepted"] = bool(row["design"]["sharpe"] >= BAR and row["validation"]["sharpe"] >= BAR)
        table[name] = row
    return table


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    daily = load_panel(LAKE, 24).until(DEV_END)
    print("panel", daily.close.shape, flush=True)
    table = screen(daily)
    for name, row in table.items():
        print(f"{name:22} sign {row['sign']:+} design {row['design']['sharpe']:5} "
              f"valid {row['validation']['sharpe']:5} {'ACCEPT' if row['accepted'] else ''}", flush=True)
    chosen = {n: r["sign"] for n, r in table.items() if r["accepted"]}

    blend = strategy.Spec(signals=chosen)
    ridge = strategy.Spec(signals={}, model="ridge")
    combos = {k: score(strategy.evaluate(daily, s), 24) for k, s in (("blend", blend), ("ridge", ridge))}
    print(json.dumps(combos), flush=True)
    best = ridge if combos["ridge"]["validation"]["sharpe"] > combos["blend"]["validation"]["sharpe"] else blend

    faster = {}
    for hours in (8, 4):
        p = load_panel(LAKE, hours).until(DEV_END)
        spec = strategy.Spec(signals=best.signals, model=best.model, hours=hours)
        faster[f"{hours}h"] = score(strategy.evaluate(p, spec), hours)
        print(hours, "h", json.dumps(faster[f"{hours}h"]), flush=True)
        base = combos[best.model]
        if all(faster[f"{hours}h"][k]["sharpe"] > base[k]["sharpe"] for k in ("design", "validation")):
            best, combos[best.model] = spec, faster[f"{hours}h"]

    (OUT / "signals.json").write_text(json.dumps({"signals": table, "combined": combos, "faster": faster}, indent=1))
    (OUT / "selection.json").write_text(json.dumps(best.to_dict(), indent=1))
    print("selected", best.to_dict())


if __name__ == "__main__":
    main()
