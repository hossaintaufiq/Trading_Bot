# Day-Trading Research Protocol (fixed BEFORE results)

## Question
Is there a long-only, spot, no-leverage day-trading rule on liquid crypto that stays profitable after costs on
data that played no part in choosing it?

## Data
1h closed candles from Binance public data, 2019-01-01 onward:
BTC, ETH, BNB, SOL, XRP, ADA, DOGE, LTC, LINK, AVAX (all vs USDT). Coins enter when they list.

## Split
| Partition | Period | Use |
|---|---|---|
| Design | 2019-01-01 .. 2022-12-31 | rank all configurations |
| Validation | 2023-01-01 .. 2024-12-31 | check the top 5 from Design |
| Final test | 2025-01-01 .. latest | ONE configuration, evaluated once |

## Candidates (54 configurations, no additions after seeing results)
1. Volatility breakout: k {0.3, 0.5, 0.7} x trend filter days {0, 10, 20} x stop {0.5, 1.0} prior-day ranges (18)
2. Intraday momentum: decision hour {7, 11, 15} x threshold {0.3, 0.6} x trend {0, 20} (12)
3. Mean reversion: z {2.0, 2.5, 3.0} x trend {0, 20} x stop {1.0, 2.0} std (12)
4. Hourly channel breakout: lookback {24, 48, 96} x volume filter {0, 1.5} x trend {0, 20} (12)

## Execution rules
- Signal at an hourly close, fill at the next hourly open. Every position closes by 23:59 UTC.
- Cost per side: 0.10% fee + 0.05% slippage + 0.01% half-spread (about 0.32% round trip).
- A bar touching both stop and target counts as the stop. A gap through the stop fills at the open.
- At most one trade per coin per day. Minimum stop distance 0.75%.
- Every order is authorized by `RiskManager`: 0.5% risk, max 2 open positions, 2% daily loss limit.
- For ranking, the 5% drawdown breaker is switched off so each rule is measured over the full period.
  The final report also shows the result with the breaker on.

## Selection and pass rule
- `t` = t-statistic of daily summed net R (days with trades). This avoids counting coins that move together
  as independent evidence.
- Design: keep configurations with at least 200 trades; take the top 5 by `t`.
- Validation: of those 5, pick the highest net R per trade. It must be > 0 with profit factor > 1.05.
- Final test PASSES only if net return > 0 AND `t` >= 1.65.

If any step fails, the result is reported as a failure. The rules are not re-tuned against the final test.
Because 54 configurations are tried, a good Design score alone means little.
