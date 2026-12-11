# All Methods: Results

Protocol: `ALL_METHODS_PROTOCOL.md` (committed before the run).
Reproduce: `python scripts/all_methods_research.py`. Price data to 2026-12-09.

**Verdict: nothing passed.**

## Price strategies

- 26 strategies. **25 lost money from 2025 onwards.**
- Winner on 2020-2024, `breakout 20d`: +4393% then, **-24.8%** since 2025. FAILED.
- The only positive one since 2025, `RSI2 dip buying`: +3.1% with a 37.4%
  drawdown and Sharpe 0.23. It ranked 25th of 26 on 2020-2024, so nobody would
  have picked it in advance.
- Buy and hold: +6548% then, -64.2% since 2025.

The huge 2020-2024 numbers come from a bull market and from choosing coins that
survived to today.

## Funding carry

| Version | 2020-2024 | 2025 onwards | Max drawdown 2025+ |
|---|---:|---:|---:|
| Protocol rule (open when 7-day funding is positive) | +49.3% | **-3.0%** (FAILED) | 3.7% |
| Always open (context only, not the registered rule) | +51.4% | +3.5% | 0.3% |

Always-open carry made about 1.8% a year since 2025. It was not the registered
rule, and the risks it leaves out (liquidation, exchange failure) are large
compared with that return.

## Conclusion

No tested method justifies using real money. Searching further on the same data
would raise the chance of a lucky-looking result without raising the chance of a
real one. New evidence has to come from new data, through paper trading.
