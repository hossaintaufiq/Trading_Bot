# Day-Trading Research Results

**Verdict: FAILED. No day-trading rule tested here is demonstrably profitable. Do not trade it with real money.**

Protocol (committed before any result): [DAY_TRADING_PROTOCOL.md](DAY_TRADING_PROTOCOL.md).
Full numbers for all 54 configurations: [day_trading_results.json](day_trading_results.json).
Data: 10 coins, 1h candles, 2019-01-01 to 2026-12-10 20:00 UTC. All figures are after costs, $1,000 start.

## Chosen rule: `breakout(k=0.7, trend=20, stop=1)`
Buy when an hourly close is above today's open + 0.7 x yesterday's range, only if yesterday closed above its
20-day average. Stop one prior-day range below. Target 3R. Sell by the end of the UTC day.

| Period | Role | Trades | Net return | Max drawdown | Profit factor | t | Holding the coins instead |
|---|---|---:|---:|---:|---:|---:|---:|
| 2019-2022 | design | 957 | +68.6% | 6.6% | 1.38 | 3.37 | +952.7% |
| 2023-2024 | validation | 562 | +6.7% | 8.1% | 1.08 | 0.63 | +425.4% |
| **2025-2026** | **final test** | **357** | **-11.5%** | **18.2%** | **0.81** | **-1.23** | **-65.7%** |

By year in the final test: 2025 -6.6%, 2026 -5.3%. With the 5% drawdown breaker on, trading stops after
57 trades at -0.9%.

## What this means
- The edge shrank at every step: strong where the rule was picked, marginal next, negative on unseen data.
- In the final test the rule made only $77.6 before any costs, against $120.7 in fees alone (plus slippage).
- It lost far less than holding the coins, but holding cash (0%) beat it.
- 32 of 54 configurations were profitable in design. That alone is not evidence: most of that period was a
  very strong bull market.
- Mean reversion lost heavily in all 12 configurations.

## Limits
- Ten coins that are still listed today (survivorship bias flatters the results).
- When several coins signal in the same hour, the two position slots go in alphabetical order.
- The daily loss limit uses realised P&L only.
- Slippage is an assumption; real fills can be worse.

## Reproduce
```bash
python scripts/fetch_intraday_history.py
python scripts/day_trading_research.py     # about 3 minutes
```
