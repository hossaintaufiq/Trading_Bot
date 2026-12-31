# Version 1: what was built and what it found

Version 1 (tag `legacy-v1`) was a paper-trading platform for spot crypto with ten
rule-based "agents", a central coordinator and a Next.js dashboard. All its code
and its full reports are in git history: `git show legacy-v1:<path>`.

**Bottom line: no version 1 strategy made money on data it had not been tuned on.**

## Final results (after costs, $1,000 start)

| Approach | Style | Result on unseen data | Verdict |
|---|---|---|---|
| 26 daily price strategies, 10 coins (2025 onwards) | multi-day | 25 of 26 lost; the pre-selected one -24.8% | failed |
| Funding carry, pre-registered rule (2025 onwards) | carry | -3.0% (always-on variant, not registered: +3.5%) | failed |
| Trend ensemble (Apr 2025 onwards) | multi-day | -1.2%, Sharpe -0.06 | failed |
| Best of 54 intraday breakouts (2025-26) | day | -11.5%, profit factor 0.81 | failed |
| Opening-range breakout, 15m (2024-26) | day | -83% to -88% | rejected |
| Dual-timeframe V2 (2024-26) | swing | -1.2% | rejected |
| Daily Donchian trend, BTC/ETH/BNB (2024-26) | multi-day | +25.6% against +55.6% for holding | not adopted |
| News veto on a 15m trend rule (2024) | day | -2.36%, no different from no veto | no effect |
| Kronos price-forecasting model | filter | directional accuracy 47.9% over 1,350 forecasts | no edge |

## Lessons carried into version 2

1. **Costs decide intraday results.** About 0.3% per round trip consumed any gross edge.
2. **Few coins means few independent bets.** Three to ten correlated majors cannot
   separate skill from the market's direction.
3. **A bull market flatters long-only rules.** Huge 2020-2024 returns reversed after.
4. **Today's coin list is biased.** Coins that died were mostly missing.
5. **Price alone was thin.** Order flow, funding and cross-sectional information
   were not used as trading signals on a broad universe.
6. **Pre-registration worked.** Several attractive in-sample numbers were correctly
   rejected because the pass mark was written down first.

## What version 2 inherits and does not

It inherits the habit of writing the protocol first. It does not inherit the code,
the architecture or the old engineering rules.

The 2025-2026 period was already looked at by version 1 for price rules on major
coins. Version 2's test on that period is therefore not perfectly unseen: the
researcher knows roughly what kind of market it was. Only forward paper trading is
fully unseen.
