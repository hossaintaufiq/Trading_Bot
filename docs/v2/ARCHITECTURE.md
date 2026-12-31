# Architecture

One Python package, one SQLite file per account mode, one static web page.

```
Binance archive ──> data.download ──> storage/lake (parquet)
                                          │
                                   data.bars / panel
                                          │
                     research.signals ─> portfolio ─> backtest ─> stats
                                          │ research.strategy (the one definition)
Binance REST ──> live.market ──> panel ───┤
                                          v
                        risk.limits ─> execution.orders ─> broker (paper | Binance)
                                          │
                                   live.store (SQLite) ──> api ──> dashboard
```

| Module | Responsibility |
|---|---|
| `neptune/data` | archive download, parsing, decision-time bars, (time x symbol) panel |
| `neptune/research` | universe, signals, weights, backtest, statistics, experiment runners |
| `neptune/risk` | limits applied to every target portfolio |
| `neptune/execution` | order planning, paper account, Binance futures adapter |
| `neptune/live` | market data, journal, trading cycle, go-live gate |
| `neptune/api` | read-only dashboard |

## Decisions

**Research and live share `research/strategy.py`.** The code that was tested is the
code that trades. A second implementation would drift.

**Portfolios, not trade signals.** Version 1 asked "buy this coin now?". Version 2
asks "how should capital be spread across many contracts today?". There are no
per-trade stops or targets; risk is controlled by diversification, equal long and
short sides, volatility targeting and account-level halts.

**No agents or coordinator.** The version 1 layer of ten agents added structure
without adding measured predictive value.

**Look-ahead is prevented by construction** (bars are labelled with the decision
time; live drops the period still forming) **and tested** (truncating the future
must not change past signals, universe or weights).

**Money** is `Decimal` in order planning and accounts. Research statistics use
floating point, where rounding is far below the noise.

**The dashboard cannot trade.** It exposes only GET endpoints and binds to localhost.

## Known limits
- Backtest fills assume the 01:00 price plus a fixed slippage; no order book or
  market impact. Small accounts only.
- Margin, liquidation and auto-deleveraging are not simulated.
- Live universe: the 150 most traded contracts of the last 24h are fetched, then
  ranked as in research. Paper and backtest may differ slightly at the margin.
- Exchange failure can lose all funds held there. Nothing here protects against it.
