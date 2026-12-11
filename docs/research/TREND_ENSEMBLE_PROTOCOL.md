# Trend Ensemble: Pre-registered Protocol

Written 2026-12-11, before any result of this strategy was computed.

## Why this strategy

The day-trading rules failed their unseen-data test (`DAY_TRADING_RESULTS.md`).
The strongest published evidence found for crypto is slower trend following:
Zarattini, Pagani & Barbon (2025), *Catching Crypto Trends* (SSRN 5209907).
This is **not** day trading: positions last days to months.

## Rules (one configuration, nothing tuned)

- Daily closes, the same 10 coins as the day-trading study.
- Nine Donchian lookbacks: 5, 10, 20, 30, 60, 90, 150, 250, 360 days.
- Each model buys when the close reaches the highest close of its lookback.
  Its trailing stop is the channel midpoint and only moves up. It exits when
  the close falls to the stop.
- Signal = fraction of the nine models that are long.
- Weight per coin = signal × min(25% / annualised 90-day volatility, 1) / number of coins.
  Long only, no leverage.
- A weight decided at one close earns the next day's return.
- Cost: 0.16% of the amount traded (fee 0.10% + slippage 0.05% + half-spread 0.01%).
- A coin joins once it has 360 days of history.

## Test window and pass mark

The paper's data ends March 2025, so only **2025-04-01 onwards** is unseen by the
people who chose these settings. Earlier years are shown for context only.

It passes only if, on the unseen window, all three hold:

1. Net return above 0.
2. Sharpe ratio at least 0.5.
3. Maximum drawdown no worse than 25%.

## Known weaknesses

- The 10 coins are ones that survived to today, which flatters earlier years.
- About 20 months of unseen data is too short to prove an edge.
- Even a pass only justifies paper trading, not real money.
