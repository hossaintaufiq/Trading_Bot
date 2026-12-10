# Update 6: API fixes and reproducibility

## Changes
- Daily-trend endpoints moved to `api/v1/endpoints/daily_trend.py`. Backtests run in a worker thread and are
  cached for 5 minutes (before: Parquet reads and backtests inside request handlers, blocking the server).
- Removed `/api/v1/simulation/{run}`: nothing used it.
- `fetch_daily_history.py --universe` downloads the 36-coin study set (the list was not recorded before).
- Live Market page now says the daily strategy does not apply the Day Trading risk limits.
- First tests for the HTTP API.

## Verification
380 tests pass. Live endpoint results are unchanged: +25.6% (2024-26); wallet +24.7%, -3.1%, -9.1%.

## Open item
`daily_trend_v1` still bypasses the Risk Manager (rule S-04). It has no take-profit, so the Risk Manager's
minimum reward:risk check cannot be applied without changing the strategy. See ADR-041.
