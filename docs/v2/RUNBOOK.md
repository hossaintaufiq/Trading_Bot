# Runbook

## Set up
```bash
pip install -r requirements.txt
python -m pytest
```

## Reproduce the research
```bash
python -m neptune.data.download        # hours of 1h data for every perpetual
python -m neptune.research.select      # design and validation only
python -m neptune.research.holdout     # refuses to run twice
```

## Paper trade
```bash
python -m neptune run --mode paper     # one rebalance now
python -m neptune daemon --mode paper  # keep running: daily rebalance, hourly limit check
python -m neptune serve                # http://127.0.0.1:8000
```
The machine must stay on. A missed rebalance is not replayed; positions are held
until the next one.

## Halts
| Trigger | Action |
|---|---|
| 15% drawdown from peak | close all, stay halted until `python -m neptune reset-halt` |
| 4% loss on the day | close all for that cycle |
| data older than 3 hours | hold, place nothing |

Before resetting a drawdown halt, work out why it happened.

## Testnet, then real money
1. Create testnet futures keys, put them in `.env`, run `--mode testnet`.
2. `python -m neptune gate` lists what still blocks live trading.
3. For live: a key with futures permission only, **no withdrawals**, IP-restricted,
   one-way position mode. Set `NEPTUNE_ENABLE_LIVE=yes-real-money`.
4. Start with an amount you can afford to lose completely.

Binance restricts futures in some countries. Check that you may legally use it
where you live before creating live keys.
