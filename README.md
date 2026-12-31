# NEPTUNE

Research and trading system for market-neutral portfolios of crypto perpetual futures.

> **The current strategy failed its out-of-sample test** (Sharpe 0.25, pass mark 1.0).
> Use it for paper trading and research only. See [docs/v2/RESULTS.md](docs/v2/RESULTS.md).

## Quick start
```bash
pip install -r requirements.txt
python -m pytest
python -m neptune run --mode paper     # one rebalance on live public data, no keys
python -m neptune serve                # dashboard at http://127.0.0.1:8000
```
`python -m neptune daemon --mode paper` keeps it running.

## What it does
Each day it ranks the 60 most traded Binance USDT perpetuals by funding carry and
30-day momentum, goes long the top and short the bottom with no net market exposure,
and sizes the book to 15% annual volatility. Real money is blocked unless the holdout
passes, 60 days of paper trading are positive, and you switch it on explicitly.

## Documents
- [Results](docs/v2/RESULTS.md)
- [Protocol](docs/v2/PROTOCOL.md)
- [Architecture](docs/v2/ARCHITECTURE.md)
- [Runbook](docs/v2/RUNBOOK.md)
- [Version 1 results](docs/legacy/OLD_RESULTS.md) (code at tag `legacy-v1`)
