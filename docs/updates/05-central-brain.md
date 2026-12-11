# Update 5: Central Brain and the four missing agents

## Added
- `brain/central_brain.py`: the state machine from AGENTS.md. Illegal transitions raise.
- Agents: `signal_validator`, `news_analyst`, `execution_manager`, `performance_auditor`.
- `database/decision_log.py`: every transition saved to SQLite, no duplicates on replay.
- Day Trading page shows what the agents did.

## Design choice
Analyst opinions and the 1,000-path simulation are recorded but do not veto trades. The rule was backtested
without those vetoes, so adding them would create an untested strategy.

## Verification
376 tests pass. Run on Feb-Mar 2024 real data: 125 signals, 77 approved and audited, 48 blocked by the
two-position limit. With valid signals, results are identical with and without the Brain.

## Limits
- News Analyst has no calendar feed.
- The paper trader re-processes all signals on each refresh (about 40 ms per signal); this will need caching
  after many months of history.
