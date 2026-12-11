# All Methods: Pre-registered Protocol

Written 2026-12-11, before any of these results (other than the trend ensemble
and buy-and-hold BTC, already reported) were computed.

## Price strategies

Daily closes, the same 10 coins, long or cash only, no leverage, 0.16% cost on
every amount traded. A position decided at one close earns the next day's return.
Families: buy and hold, moving average filter, moving average cross, MACD,
time-series momentum, channel breakout, RSI and Bollinger mean reversion,
cross-sectional momentum and reversal, trend ensemble. The exact list is
`strategies()` in `backend/app/simulation/method_zoo.py`.

**Selection:** the single strategy with the highest Sharpe over 2020-2024.
**Judgement:** that strategy on 2025-01-01 onwards. Pass = net return above 0,
Sharpe at least 0.5, maximum drawdown no worse than 25%. Other strategies that
look good in 2025+ are not winners: with this many tries, some will by luck.

## Funding carry (judged separately)

Hold the coin and short the same amount of its perpetual future, collecting the
funding payment. Capital needed = 1.5 x position. A coin's position is open while
its average funding over the previous 7 days is positive. Cost 0.32% of position
value (both legs) on each open or close. Pass = same three conditions on 2025+.

Not modelled: price gaps between the two legs, liquidation of the short,
exchange failure. All three can lose money, the last one all of it.

## Caveat

2025-2026 has already been looked at twice in this project. A pass here is a
reason to paper trade, not proof, and not a reason to use real money.
