# Research protocol (written before any result was computed)

Date: 2026-12-31. Changes after this commit must be listed under "Amendments" with
the reason and what had been seen at that point.

## Question
Can a market-neutral portfolio of Binance USDT-margined perpetuals earn a positive
return after fees, slippage and funding, on data not used to build it?

## Data
Binance public archive: 1h klines and funding rates for every USDT perpetual that
ever appears there, delisted ones included. 2020-01 to 2026-11. Non-crypto contracts
are excluded (`neptune/data/universe.py`).

## Universe (point in time)
At each day's 00:00 UTC: contracts with at least 30 days of history, ranked by the
median daily quote volume of the previous 30 days; the top 60 are tradable.

## Timing
Signals use only hours that had closed by 00:00 UTC. Trades fill at the 01:00 UTC
price (close of the first hour). A position then earns price moves and pays or
receives each funding settlement until the next rebalance.

## Periods
| Name | Dates | Use |
|---|---|---|
| Design | 2020-07-01 to 2022-12-31 | build and compare anything |
| Validation | 2023-01-01 to 2024-12-31 | accept or reject |
| Holdout | 2025-01-01 to 2026-11-30 | one evaluation of the final portfolio |

## Costs
Per side on traded notional: 0.05% taker fee + 0.05% slippage. Stress case: double.
Actual funding is charged.

## Portfolio construction (fixed for every signal)
Cross-sectional rank of the signal, demeaned, scaled to gross exposure 1.0, so long
and short sides are equal. No single name above 5%. The combined portfolio is scaled
to 15% annual volatility from its own trailing 30-day returns, with gross capped at 2.

## Candidate signals
Momentum (7, 14, 30, 90 days); reversal (1, 3 days); funding carry (1, 7 days);
taker-buy imbalance (1, 7 days); low volatility; low beta to BTC; distance from
30-day high; volume surge; illiquidity; intraday-range and overnight-hour variants.
Each may be used with either sign, chosen on design data only.

## Acceptance
A signal is accepted if its net Sharpe is at least 0.5 in design **and** in
validation. The portfolio is the equal-weight blend of accepted signals. A ridge
regression on the same features, refit walk-forward, competes as one more candidate
and replaces the blend only if its validation Sharpe is higher.

## Pass mark for the holdout (all must hold)
1. Net Sharpe at least 1.0.
2. Positive net return in 2025 and in 2026.
3. Maximum drawdown no worse than 20%.
4. Still positive with doubled costs.
5. Block-bootstrap probability that the true Sharpe is above zero at least 90%.

Failing any one means the result is reported as failed and live trading stays off.

## Secondary question: faster trading
The accepted blend is also run with 4h and 8h rebalancing on design and validation.
It is adopted only if better after costs in both.

## Before real money (even after a pass)
60 days of forward paper trading with realised Sharpe above zero and tracking error
to the backtest within tolerance, then an exchange testnet run, then a small amount.

## Amendments

### 1. Construction round (2026-12-31, holdout still unopened)

**What had been seen:** round 1 on design and validation. Only `carry_7d` passed
(Sharpe 1.97 design, 0.66 validation). Drawdown was 28-30%, above the 20% holdout
limit. Ridge failed. Nothing from 2025 onwards had been computed.

**Why:** the failure looked like unmanaged risk (market beta, a few volatile names)
rather than a lack of signal.

**Exactly 16 variants, every combination of:**
- signals: `carry_7d`, or `carry_7d` + `momentum_30d` (carry shorts crowded winners;
  trend offsets that)
- beta neutral: off / on (60-day beta to the equal-weight universe)
- inverse-volatility sizing: off / on (30-day)
- universe: 60 / 100 names

**Choice:** the highest value of min(design Sharpe, validation Sharpe). It replaces
the round 1 selection. The holdout pass mark is unchanged.

**Cost of this round:** validation is no longer clean evidence, since it now helps
choose. Only the holdout and forward paper trading still are.

### 2. Models, tuning and long replay (2026-12-31, after the holdout failed)

**What had been seen:** everything, including the holdout. Nothing run under this
amendment can pass or replace the holdout verdict. It was requested by the owner.

- Walk-forward models: ridge, gradient boosting, small neural net; each with weight
  smoothing of 0, 3 or 7 days half-life. The frozen rule gets the same smoothing.
- Two picks are reported: **honest** (best weakest-period Sharpe on 2020-24, then
  read on 2025-26) and **hindsight** (best 2025-26 Sharpe, which is fitting to the
  test data and is not evidence).
- Bitcoin only, from 2011: long-or-cash trend rules, re-chosen every January from
  earlier years only. Data: Coin Metrics daily reference price (starts 2010-07).
