# Update 2: Remove invalid results and overstated claims

## Problems
- `/command-center` showed "+5.80%" and "0 breaker trips in 34 months" from a backtest with a look-ahead bug
  (ADR-037), under a tab called "3-Year Stress Test Proof" (rule S-07).
- It also showed hardcoded agent statuses and "last actions" for agents that do not run (rule S-06).
- The README described a Central Brain, Monte Carlo gating and Risk Manager approval that the running system
  does not have, and pointed to the wrong API docs URL.

## Changes
- Deleted the Command Center page and its navigation entry (recoverable from git history).
- README now states what is and is not implemented; API docs URL is `/api/docs`.

## Verification
`npx tsc --noEmit` and `npx vitest run` pass.
