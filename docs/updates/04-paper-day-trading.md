# Update 4: Paper day-trading platform

## Added
- `simulation/paper_day_trader.py`: runs the frozen ADR-039 rule forward from 2026-12-11 on live hourly candles.
- `GET /api/v1/day-trading`, refreshed in the background every 2 minutes.
- Dashboard page `/day-trading`: practice balance, watchlist with trigger prices, trade list, and a warning that
  the rule failed its final test.

## Verification
369 backend tests, frontend type-check, tests and production build pass. Backend and page were run locally
against live Binance public data.

## Limits
Paper only. The balance is rebuilt by replaying candles from the start date, so it survives restarts.
