# NEPTUNE — Project Status (2026-12-11)

## Bottom line
The software works as a **paper** trading and research platform. **No strategy in it is proven to make money.**
Do not trade any of them with real funds.

## Strategy results (after costs)
| Strategy | Style | Unseen-data result | Status |
|---|---|---|---|
| Intraday breakout (best of 54) | day trading | -11.5% (2025-26) | failed; running as paper forward test |
| Opening-range breakout | day trading | -83% to -88% (2024-26) | rejected (ADR-038) |
| Dual-timeframe V2 | intraday swing | -$12 on $1,000 (2024-26) | rejected (ADR-037) |
| Daily trend, BTC/ETH/BNB | multi-day | +25.6% (2024-26) vs +55.6% holding; lost in 2025 and 2026 | research view only |

## What works
- Day Trading page: live watchlist for 10 coins, paper trades, agent activity.
- All ten agents, coordinated by the Central Brain, with a SQLite audit trail.
- Risk Manager on every paper order: 0.5% risk, 2 positions, 2% daily loss limit, 5% drawdown stop.
- Live Market page for the daily strategy.
- Backtesting with tests against look-ahead.
- CI on every pull request.

## Known gaps
- News Analyst has no event calendar feed.
- `daily_trend_v1` does not use the Risk Manager (ADR-041).
- The paper day trader re-processes its whole history on each refresh; needs caching after some months.
- Twenty research audit tests need local data files and are skipped on a fresh clone.
- Many older research modules exceed the 300-line guideline (E-01) and duplicate each other.
- Docker images were not rebuilt or tested after these changes.

## Running it
```bash
cp .env.example .env
cd backend && pip install -r requirements.txt && python -m uvicorn app.main:app --port 8000
# second terminal
cd frontend && npm install && npm run dev      # http://localhost:3000/day-trading
```

## What would change the bottom line
Several months of forward paper results from a rule that was fixed in advance. The day trader is collecting
that from 2026-12-11. The Performance Auditor reports "insufficient sample" below 30 closed trades, and even a
positive result after that can be luck.
