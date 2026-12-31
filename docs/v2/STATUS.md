# Status at the end of 2026-12-31

## Where things stand
| Item | State |
|---|---|
| Version 2 (data, research, trading, terminal) | in `main` |
| Strategy | failed on unseen data; paper only |
| Paper journal | two cycles on 2026-12-31, on one machine (`storage/state/paper.db`) |
| Continuous paper daemon | **not running** |
| Testnet | never connected |
| Real money | blocked |
| CI results on GitHub | not checked from the development machine |

## Next, in order
1. Decide the paper balance (10,000 USDT avoids most skipped orders). To restart the
   record, move `storage/state/paper.db` aside before the next run.
2. Start `python -m neptune daemon --mode paper` on a machine that stays on. Nothing
   new is learned about the strategy until this collects data.
3. Check the CI results for `main`.
4. After a few weeks, compare paper returns with the backtest for the same days.
5. Run one testnet cycle to verify the exchange adapter.

## Ideas for a new, separately pre-registered study
Judge these only on data after 2026-12-31:
- passive (maker) execution to cut costs
- slower turnover
- open interest, liquidations, order-book depth, cross-exchange funding

Do not re-tune on 2025-2026 and call the result evidence.

## Local leftovers
An untracked `frontend/` folder (old `node_modules` and an `AGENTS.md`) remains from
version 1, along with old data under `storage/`. Neither is used.
