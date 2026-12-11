"""Runs docs/research/DAY_TRADING_PROTOCOL.md end to end. Usage: python scripts/day_trading_research.py"""
import json
import sys
from decimal import Decimal
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.data.market.intraday_history import SYMBOLS, load_hourly  # noqa: E402
from app.simulation.intraday_backtest import candidates_for, run_portfolio, stats  # noqa: E402
from app.strategies.intraday import Features, all_rules  # noqa: E402

DESIGN = ("2019-01-01", "2023-01-01")
VALIDATION = ("2023-01-01", "2025-01-01")
FINAL = ("2025-01-01", "2100-01-01")
OUT = ROOT / "docs" / "research" / "day_trading_results.json"


def within(cands, period):
    a, b = (pd.Timestamp(x, tz="UTC") for x in period)
    return [c for c in cands if a <= c.fill_time < b]


def line(label, s):
    print(f"{label:<52} n={s['trades']:>5}  net {s['net_return_pct']:>+7.1f}%  DD {s['max_drawdown_pct']:>5.1f}%  "
          f"PF {s['profit_factor']:.2f}  R {s['avg_net_r']:>+.3f}  t {s['t_stat']:>+.2f}  "
          f"gross ${s['gross_pnl']:>+8.1f}  fees ${s['fees']:>7.1f}", flush=True)


def main():
    data = {s: load_hourly(s) for s in SYMBOLS}
    features = {s: Features(df) for s, df in data.items()}
    last = max(df["timestamp"].iloc[-1] for df in data.values())
    rules = {r.name: r for r in all_rules()}
    cands = {}
    report = {"data_through": str(last), "symbols": SYMBOLS, "configurations": len(rules)}

    print("== DESIGN 2019-2022: all 54 configurations ==", flush=True)
    design = {}
    for name, rule in rules.items():
        cands[name] = [c for s in SYMBOLS for c in candidates_for(s, features[s], rule)]
        design[name] = stats(run_portfolio(within(cands[name], DESIGN), name, breaker=False))
        line(name, design[name])
    eligible = [n for n in design if design[n]["trades"] >= 200]
    top = sorted(eligible, key=lambda n: design[n]["t_stat"], reverse=True)[:5]
    report["design"] = design
    report["design_profitable_count"] = sum(1 for s in design.values() if s["net_return_pct"] > 0)

    print("\n== VALIDATION 2023-2024: top 5 from design ==")
    validation = {}
    for name in top:
        validation[name] = stats(run_portfolio(within(cands[name], VALIDATION), name, breaker=False))
        line(name, validation[name])
    report["validation"] = validation
    chosen = max(validation, key=lambda n: validation[n]["avg_net_r"])
    v = validation[chosen]
    report["chosen"] = chosen
    report["validation_passed"] = v["avg_net_r"] > 0 and v["profit_factor"] > 1.05

    if not report["validation_passed"]:
        report["verdict"] = "FAILED at validation: no configuration survived. Final test not run."
    else:
        print("\n== FINAL TEST 2025-now: one configuration, once ==")
        final_cands = within(cands[chosen], FINAL)
        free = run_portfolio(final_cands, chosen, breaker=False)
        guarded = run_portfolio(final_cands, chosen, breaker=True)
        report["final_test"], report["final_test_with_breaker"] = stats(free), stats(guarded)
        line("breaker off (judged by protocol)", report["final_test"])
        line("breaker on (how paper trading would run)", report["final_test_with_breaker"])
        years = {}
        for y in sorted({c.fill_time.year for c in final_cands}):
            sub = [c for c in final_cands if c.fill_time.year == y]
            years[str(y)] = stats(run_portfolio(sub, chosen, breaker=False))
        report["final_test_by_year"] = years
        passed = report["final_test"]["net_return_pct"] > 0 and report["final_test"]["t_stat"] >= 1.65
        report["verdict"] = "PASSED final test" if passed else "FAILED final test"

    # Diagnostic only (not used for selection): how much of the outcome is trading cost?
    no_cost = {}
    for label, period in [("design", DESIGN), ("validation", VALIDATION)]:
        no_cost[label] = stats(run_portfolio(within(cands[chosen], period), chosen, breaker=False,
                                             fee=Decimal(0), penalty=Decimal(0)))
    report["chosen_with_zero_costs"] = no_cost

    OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"\nChosen: {chosen}\nVERDICT: {report['verdict']}\nProfitable in design: "
          f"{report['design_profitable_count']}/54\nZero-cost (diagnostic): "
          f"design {no_cost['design']['net_return_pct']:+.1f}%, validation {no_cost['validation']['net_return_pct']:+.1f}%")


if __name__ == "__main__":
    main()
