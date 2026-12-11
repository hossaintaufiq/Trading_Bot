"""Runs docs/research/ALL_METHODS_PROTOCOL.md. Usage: python scripts/all_methods_research.py"""
import sys
from datetime import datetime, timezone
from pathlib import Path

import httpx
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "scripts"))
from app.data.market.intraday_history import SYMBOLS  # noqa: E402
from app.simulation.method_zoo import carry_returns, net_returns, strategies  # noqa: E402
from trend_ensemble_research import daily_closes  # noqa: E402

CACHE = ROOT / "storage" / "research" / "funding"
URL = "https://fapi.binance.com/fapi/v1/fundingRate"


def funding_history(symbol):
    """Daily total funding rate from Binance's public endpoint, cached locally."""
    path = CACHE / f"{symbol}.parquet"
    if not path.exists():
        rows, start = [], int(datetime(2019, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
        with httpx.Client(timeout=30) as client:
            while True:
                reply = client.get(URL, params={"symbol": symbol, "startTime": start, "limit": 1000})
                reply.raise_for_status()
                batch = reply.json()
                rows += batch
                if len(batch) < 1000:
                    break
                start = batch[-1]["fundingTime"] + 1
        CACHE.mkdir(parents=True, exist_ok=True)
        pd.DataFrame({"time": pd.to_datetime([r["fundingTime"] for r in rows], unit="ms", utc=True),
                      "rate": [float(r["fundingRate"]) for r in rows]}).to_parquet(path)
    frame = pd.read_parquet(path).set_index("time")["rate"]
    return frame.resample("1D").sum(min_count=1)


def measure(r):
    equity = (1 + r).cumprod()
    return {"net": (equity.iloc[-1] - 1) * 100,
            "dd": (1 - equity / equity.cummax().clip(lower=1)).max() * 100,
            "sharpe": r.mean() / r.std() * np.sqrt(365) if r.std() else 0.0}


def show(name, old, new):
    print(f"{name:<28} 2020-24: {old['net']:>+8.1f}% (Sharpe {old['sharpe']:>+5.2f})   "
          f"2025-now: {new['net']:>+7.1f}% (Sharpe {new['sharpe']:>+5.2f}, drop {new['dd']:>4.1f}%)")


def passed(m):
    return m["net"] > 0 and m["sharpe"] >= 0.5 and m["dd"] <= 25


def split(r):
    return measure(r["2020-01-01":"2024-12-31"]), measure(r["2025-01-01":])


def main():
    closes = pd.DataFrame({s: daily_closes(s) for s in SYMBOLS})
    results = {name: split(net_returns(closes, build)) for name, build in strategies().items()}
    print(f"== {len(results)} price strategies, data to {closes.index[-1].date()} ==")
    for name, (old, new) in sorted(results.items(), key=lambda kv: -kv[1][0]["sharpe"]):
        show(name, old, new)
    winner = max(results, key=lambda n: results[n][0]["sharpe"])
    positive = sum(1 for _, new in results.values() if new["net"] > 0)
    print(f"\nProfitable since 2025: {positive} of {len(results)}")
    print(f"Winner on 2020-24: {winner} -> {'PASSED' if passed(results[winner][1]) else 'FAILED'} on 2025-now")

    funding = pd.DataFrame({s: funding_history(s) for s in SYMBOLS}).iloc[:-1]
    print(f"\n== Funding carry, data to {funding.index[-1].date()} ==")
    for label, filtered in [("carry (protocol rule)", True), ("carry always on (context)", False)]:
        r = carry_returns(funding, filtered)
        old, new = split(r)
        show(label, old, new)
        if filtered:
            for year in sorted(set(r.index.year)):
                print(f"    {year}: {measure(r[r.index.year == year])['net']:+.1f}%")
            print(f"Carry -> {'PASSED' if passed(new) else 'FAILED'} on 2025-now")


if __name__ == "__main__":
    main()
