# Results

**Verdict: FAILED. No strategy here is shown to be profitable. Do not use real money.**

Protocol: [PROTOCOL.md](PROTOCOL.md), committed before any result. Run on 2026-12-31.
Data: 894 USDT perpetuals from Binance's archive, delisted ones included, 2020-01 to 2026-11.
All figures are after 0.10% per side (fee plus slippage) and actual funding.

## Round 1: 18 signals, each alone
Sharpe ratio; the sign of each signal was chosen on design data.
Full figures: [results/signals.json](results/signals.json).

| Signal | Design 2020-22 | Validation 2023-24 |
|---|---:|---:|
| carry_7d | 1.97 | 0.66 (**only one accepted**) |
| carry_1d | 2.18 | -0.98 |
| flow_7d | 1.89 | 0.31 |
| range_position_7d | 1.74 | -1.25 |
| illiquidity_30d | 0.93 | 0.36 |
| near_high_30d | 0.91 | -0.34 |
| momentum_30d | 0.68 | 0.34 |
| momentum_7d | 0.60 | -0.82 |
| flow_1d | 0.38 | -1.98 |
| momentum_90d | 0.34 | 0.40 |
| overnight_drift_30d | 0.26 | 0.03 |
| volume_surge | 0.21 | -0.65 |
| momentum_14d | 0.19 | -0.26 |
| low_vol_30d | 0.13 | 0.21 |
| trade_size_7d | 0.05 | -0.03 |
| low_beta_60d | -0.17 | -1.39 |
| reversal_3d | -0.40 | -0.96 |
| reversal_1d | -1.47 | -1.87 |

| Combined | Design | Validation |
|---|---:|---:|
| Blend of accepted signals | 1.29 | 0.96 |
| Walk-forward ridge on all signals | -0.20 | -1.36 |
| Blend, 8h rebalance | 1.59 | 0.78 (not adopted) |
| Blend, 4h rebalance | 1.38 | 0.61 (not adopted) |

Trading faster did not help, so the system rebalances daily.

## Round 2: 16 declared construction variants
Added by amendment 1 before the holdout was opened.
Full figures: [results/construction.json](results/construction.json).

Selected: `carry_7d` + `momentum_30d`, beta-neutral, inverse-volatility sized, 60 names.

| | Sharpe | Max drawdown |
|---|---:|---:|
| Design | 1.63 | 22% |
| Validation | 1.19 | 16% |

## Holdout: 2025-01-01 to 2026-11-30, evaluated once
[results/holdout.json](results/holdout.json), including every daily return.

| Check | Result | Pass mark | |
|---|---:|---:|---|
| Net Sharpe | 0.25 | 1.0 | fail |
| Return 2025 / 2026 | +6.9% / -1.2% | both positive | fail |
| Max drawdown | 19.6% | 20% or less | pass |
| Return with doubled costs | -13.1% | positive | fail |
| Bootstrap probability of positive mean | 63% | 90% | fail |

Total return +5.6% (2.9% a year) at 17% volatility.

Sum of daily contributions: price moves -2.7%, funding received +30.5%, costs -19.5%.

## What this says
1. The carry payment was real and large, but the coins that paid it tended to move
   against the position, and trading consumed most of what was left.
2. Removing all costs would still not reach a Sharpe of 1.0.
3. Performance fell at every step away from the data used to choose: 1.63, 1.19, 0.25.
4. Faster trading, order-flow signals and a fitted model did not rescue it.

## Limits of this study
- 34 combinations of choices were compared on design and validation (18 signals, 16
  variants), so the development figures are inflated by selection.
- Fills assume a fixed slippage with no order book or market impact. Real costs on
  smaller contracts may be higher.
- Margin and liquidation are not simulated.
- The researcher already knew the general character of 2025-26 from version 1.
- The backtest's drawdowns (16-22%) exceed the live halt at 15%, so live trading
  would have stopped at some point and diverged from these figures.

## What happens next
The holdout is used. Any change made now and re-tested on 2025-26 would be fitting to
it, so it cannot count as evidence. The selected strategy runs on paper to collect
data nobody has seen. Ideas worth a **new** pre-registration, judged only on future
data:
- passive (maker) execution, since costs were most of the shortfall
- less turnover through weight smoothing
- inputs not used here: open interest, liquidations, order-book depth, cross-exchange
  funding differences

## Amendment 2: models, tuning and long replay (after the holdout)
Run after the failure, so none of it can change the verdict above.
Full figures: [results/tune.json](results/tune.json), [results/btc_long.json](results/btc_long.json).

Sharpe ratio, best smoothing setting per model chosen with sight of 2025-26:

| Model | 2020-22 | 2023-24 | 2025-26 |
|---|---:|---:|---:|
| Frozen rule, no smoothing | 1.63 | 1.16 | 0.25 |
| Walk-forward ridge, 7d | 0.38 | -0.69 | -0.05 |
| Gradient boosting, 7d | 0.10 | -0.53 | -0.13 |
| Neural net, 7d | 0.60 | -0.38 | 0.02 |

Twelve of the fifteen settings are model-based and all twelve lost money in 2023-24
and lost or broke even in 2025-26. Even picking with hindsight, nothing beat the
frozen rule. (Its 2023-24 figure differs slightly from 1.19 above because this run
loads the full sample.)

Paper replay of the frozen rule, $1,000 from July 2020: about $1,890 by end 2022,
$2,740 by end 2024, $2,900 by November 2026. The first two stretches were used to
build and choose it. Its drawdown passed 15%, so the live halt would have stopped it.

### Bitcoin only, long or cash, 2011 to 2026
Rule re-chosen each January from earlier years; 0.15% cost per change.

| $1,000 invested from | Trend rule | Worst fall | Holding | Worst fall |
|---|---:|---:|---:|---:|
| 2011 | $282,560,020 | 78% | $255,399,555 | 93% |
| 2018 | $5,955 | 59% | $5,504 | 81% |
| 2025 | $748 | 36% | $820 | 49% |

The 2011 figures could not have been earned: early markets were tiny, unreliable and
partly lost to exchange failures.
