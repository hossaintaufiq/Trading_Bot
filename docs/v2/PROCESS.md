# How version 2 was built (2026-12-31)

| Step | What happened |
|---|---|
| 1 | Reviewed version 1: nothing had passed. Recorded in `docs/legacy/OLD_RESULTS.md`. |
| 2 | Chose a different question: cross-sectional, market-neutral perpetuals, with funding and order-flow data. |
| 3 | Wrote the protocol and pass mark before computing any result. |
| 4 | Built download, panel, signals, portfolio, backtest and tests. |
| 5 | Round 1: one of 18 signals passed; the fitted model failed. |
| 6 | Declared 16 construction variants (amendment 1), then ran them. |
| 7 | Froze the selection and ran the holdout once. It failed. |
| 8 | Ran one real paper cycle and checked the dashboard. |

## Errors found and fixed along the way
| Error | Effect if missed | Found by | When |
|---|---|---|---|
| Timezone dropped when grouping funding | funding silently zero everywhere | unit test | before any result |
| Carry signal saw settlements up to 1h after the decision | look-ahead | review | before any result |
| Funding history not paged in live data | stale carry signal for frequent-funding contracts | review | before the first paper cycle |
| Daily bars judged stale after 3 hours | most manual runs would refuse to trade | review | before the first paper cycle |
| Opening balance not recorded | first cycle's costs hidden | dashboard check | after the first paper cycle |

## Not verified
- The Binance order adapter has been tested against a mock only, never the testnet.
  Testnet runs also size orders from mainnet prices and lot sizes.
- The long-running daemon has not been observed over a full day.
- CI has not run for this version until the pull requests are opened.
