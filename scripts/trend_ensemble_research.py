"""Runs docs/research/TREND_ENSEMBLE_PROTOCOL.md. Usage: python scripts/trend_ensemble_research.py"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.data.market.intraday_history import SYMBOLS, load_hourly  # noqa: E402
from app.simulation.trend_ensemble import portfolio_returns  # noqa: E402

UNSEEN = "2025-04-01"


def daily_closes(symbol):
    hourly = load_hourly(symbol).set_index("timestamp")["close"].astype(float)
    days = hourly.resample("1D")
    # The last day is dropped unless finished; earlier days may miss an hour.
    closes = days.last()
    if days.count().iloc[-1] < 24:
        closes = closes.iloc[:-1]
    return closes.dropna()


def line(label, r):
    equity = (1 + r).cumprod()
    total = (equity.iloc[-1] - 1) * 100
    dd = (1 - equity / equity.cummax().clip(lower=1)).max() * 100
    sharpe = r.mean() / r.std() * np.sqrt(365) if r.std() else 0.0
    print(f"{label:<34} net {total:>+8.1f}%  max drop {dd:>5.1f}%  Sharpe {sharpe:>+.2f}  $1000 -> ${1000 + total * 10:,.0f}")
    return total, dd, sharpe


def main():
    closes = pd.DataFrame({s: daily_closes(s) for s in SYMBOLS})
    returns = portfolio_returns(closes)
    btc = closes["BTCUSDT"].pct_change(fill_method=None).fillna(0.0)
    print(f"Data {closes.index[0].date()} to {closes.index[-1].date()}\n")
    for year in range(2020, closes.index[-1].year + 1):
        line(f"{year}", returns[returns.index.year == year])
    print()
    line("Context: 2020 to Mar 2025", returns["2020-01-01":"2025-03-31"])
    total, dd, sharpe = line("UNSEEN: Apr 2025 to now", returns[UNSEEN:])
    line("Holding BTC, same unseen window", btc[UNSEEN:])
    passed = total > 0 and sharpe >= 0.5 and dd <= 25
    print(f"\nVERDICT: {'PASSED' if passed else 'FAILED'}")


if __name__ == "__main__":
    main()
