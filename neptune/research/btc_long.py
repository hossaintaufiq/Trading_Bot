"""Bitcoin long-or-cash trend rules since 2011, re-chosen yearly from the past only.

Usage: python -m neptune.research.btc_long
"""
import io
import json

import httpx
import pandas as pd

from neptune.research import stats
from neptune.research.select import OUT

URL = "https://raw.githubusercontent.com/coinmetrics/data/master/csv/btc.csv"
COST = 0.0015
WINDOWS = (10, 20, 50, 100, 200)


def rules(price: pd.Series) -> dict[str, pd.Series]:
    """Position (1 or 0) decided at each close."""
    out = {}
    for n in WINDOWS:
        out[f"above_ma_{n}"] = (price > price.rolling(n).mean()).astype(float)
        out[f"momentum_{n}"] = (price > price.shift(n)).astype(float)
    return out


def net_returns(price: pd.Series, position: pd.Series) -> pd.Series:
    held = position.shift(1).fillna(0.0)  # decided yesterday, earns today
    return held * price.pct_change().fillna(0.0) - held.diff().abs().fillna(0.0) * COST


def walk_forward(price: pd.Series, first_year: int = 2011) -> tuple[pd.Series, dict]:
    positions = rules(price)
    returns = {k: net_returns(price, v) for k, v in positions.items()}
    chosen, picks = pd.Series(0.0, index=price.index), {}
    for year in range(first_year, price.index[-1].year + 1):
        past = {k: stats.sharpe(r[r.index.year < year]) for k, r in returns.items()}
        best = max(past, key=past.get)
        picks[year] = best
        mask = price.index.year == year
        chosen[mask] = positions[best][mask]
    net = net_returns(price, chosen)
    return net[net.index.year >= first_year], picks


def main() -> None:
    raw = pd.read_csv(io.StringIO(httpx.get(URL, timeout=120).text), usecols=["time", "PriceUSD"])
    price = raw.dropna().set_index(pd.to_datetime(raw.dropna()["time"], utc=True))["PriceUSD"]
    net, picks = walk_forward(price)
    hold = price.pct_change().loc[net.index]
    out = {"data_to": str(price.index[-1].date()), "picks": picks}
    for name, r in (("trend", net), ("hold", hold)):
        out[name] = {}
        for label, part in (("2011_on", r), ("2018_on", r.loc["2018":]), ("2025_on", r.loc["2025":])):
            out[name][label] = stats.summary(part)
            s = out[name][label]
            print(f"{name:6} {label}: $1000 -> ${1000 * (1 + s['return']):,.0f}  Sharpe {s['sharpe']:.2f}  "
                  f"worst fall {s['max_drawdown']:.0%}")
    print({y: f"{v:+.0%}" for y, v in out["trend"]["2011_on"]["by_year"].items()})
    (OUT / "btc_long.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
