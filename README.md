# NEPTUNE

A research and paper-trading system for market-neutral portfolios of Binance
USDT-margined perpetual futures, with a web trading terminal.

> [!WARNING]
> **The strategy does not have a demonstrated edge.** On data it had not seen
> (2025 to November 2026) it scored a Sharpe ratio of 0.25 against a pass mark of
> 1.0, and lost money when trading costs were doubled. Use it for paper trading and
> research. Do not use real money. Nothing here is financial advice.

![Trading terminal](docs/v2/img/dashboard.png)

## Contents
- [Results at a glance](#results-at-a-glance)
- [How the strategy works](#how-the-strategy-works)
- [Quick start](#quick-start)
- [The terminal](#the-terminal)
- [Commands](#commands)
- [Configuration](#configuration)
- [Reproducing the research](#reproducing-the-research)
- [Risk controls](#risk-controls)
- [Testnet and real money](#testnet-and-real-money)
- [Project layout](#project-layout)
- [HTTP API](#http-api)
- [Testing](#testing)
- [Limits](#limits)
- [Troubleshooting](#troubleshooting)
- [Documents](#documents)

## Results at a glance

All figures are after 0.10% cost per side and actual funding.

| Period | How the data was used | Sharpe | Max drawdown |
|---|---|---:|---:|
| Jul 2020 to 2022 | design | 1.63 | 22% |
| 2023 to 2024 | choosing between variants | 1.19 | 16% |
| **2025 to Nov 2026** | **tested once, unseen** | **0.25** | **19.6%** |

- Unseen period: +5.6% in total (2025 +6.9%, 2026 -1.2%); -13.1% with doubled costs.
- 18 signals, 16 portfolio variants and three kinds of model (ridge, gradient
  boosting, neural net) were tried. None of the models made money in 2023-24 or 2025-26.
- Version 1 of this project found no profitable rule either.

Full detail: [docs/v2/RESULTS.md](docs/v2/RESULTS.md).

## How the strategy works

Once a day, shortly after 00:00 UTC:

1. **Universe:** the 60 most traded perpetuals, judged only on what was known then.
2. **Two signals**, each ranked across contracts:
   - *funding carry:* prefer contracts whose longs have been paid over the last 7 days;
   - *momentum:* prefer contracts that rose over the last 30 days.
3. **Portfolio:** long the top, short the bottom; volatile names get less money;
   exposure to the overall market is removed.
4. **Sizing:** scaled to 15% annual volatility, at most twice the account.
5. **Risk check**, then orders.

It holds many small positions at once. There are no per-trade stop losses or price
targets.

## Quick start

Needs Python 3.11 or newer. No API keys and no Node.js.

```bash
git clone https://github.com/hossaintaufiq/Trading_Bot.git
cd Trading_Bot
pip install -r requirements.txt
python -m pytest
python -m neptune run --mode paper     # one rebalance on live public data (about 5 minutes)
python -m neptune serve                # http://127.0.0.1:8000
```

To keep paper trading, leave this running on a machine that stays on:

```bash
python -m neptune daemon --mode paper
```

It rebalances daily at 01:05 UTC and checks the loss limits every hour. A missed day
is not replayed.

### Account size
With the default 1,000 USDT, many target positions are below the exchange's minimum
order and are skipped (24 of 57 in the first run), so the paper portfolio differs from
the one tested. Set `NEPTUNE_PAPER_CASH=10000` before the first run to get closer.

## The terminal

| Area | What it shows |
|---|---|
| Top strip | equity, return, open profit/loss, exposure, fees, unseen-test result |
| Contracts | your holdings with live profit/loss; search any contract |
| Chart | 15m, 1h, 4h, daily candles; volume, EMA 20/50, RSI 14, funding; your fills and average entry |
| Bot actions | BUY, SELL, HOLD or SKIP for each contract, with the inputs behind the choice |
| Positions | entry, current price, value, profit/loss, long/short/net exposure |
| Time Machine | 10,000 resampled outcomes for one long or short trade |
| Performance | your equity, and the unseen-test equity and drawdown |
| Fill history | every simulated or real fill |
| Safety | what still blocks live trading |

Scroll to zoom the chart and drag to move it. `/?symbol=ETHUSDT` opens a contract and
`/#tm` opens a tab. The dashboard can only read; it cannot place orders.

**About the Time Machine:** it reshuffles the last 90 days of a contract's hourly
moves with the average trend removed. It shows how wide the outcomes are. It does
**not** predict direction.

## Commands

| Command | Does |
|---|---|
| `python -m neptune run --mode paper` | one rebalance now |
| `python -m neptune daemon --mode paper` | rebalance daily, check limits hourly |
| `python -m neptune status --mode paper` | last equity, halt state, last cycle |
| `python -m neptune serve` | dashboard on port 8000 |
| `python -m neptune gate` | list what blocks live trading |
| `python -m neptune reset-halt --mode paper` | clear a drawdown halt |

`--mode` is `paper`, `testnet` or `live`. Each keeps its own journal.

## Configuration

Copy `.env.example` to `.env`. Git ignores it.

| Variable | Default | Meaning |
|---|---|---|
| `NEPTUNE_PAPER_CASH` | 1000 | paper starting balance, read on the first run |
| `NEPTUNE_STATE_DIR` | `storage/state` | where journals are kept |
| `BINANCE_API_KEY`, `BINANCE_API_SECRET` | empty | testnet and live only |
| `NEPTUNE_ENABLE_LIVE` | unset | must be `yes-real-money` for live |

## Reproducing the research

```bash
python -m neptune.data.download        # about 30 minutes, about 600 MB
python -m neptune.research.select      # round 1: each signal, design and validation
python -m neptune.research.construction # round 2: the 16 declared variants
python -m neptune.research.holdout     # refuses to run while holdout.json exists
python -m neptune.research.tune        # models and smoothing (after the holdout)
python -m neptune.research.btc_long    # Bitcoin-only replay from 2011
```

`select` and `construction` overwrite `docs/v2/results/selection.json`, so run them in
that order. The data is Binance's public archive, delisted contracts included.

**Method:** the [protocol](docs/v2/PROTOCOL.md) and pass mark were committed before any
result. Later additions are recorded as amendments. Tests check that removing future
data does not change past signals or weights.

## Risk controls

| Trigger | Action |
|---|---|
| 15% fall from peak equity | close everything; stay halted until reset by hand |
| 4% loss in a day | close everything for that cycle |
| data more than 3 hours overdue | hold; place no orders |
| one position above 10% of equity | cut to 10% |
| gross exposure above 2x, or net above 10% | scale down |

The backtest's drawdowns (16-22%) exceed the 15% halt, so live trading would have
stopped at some point and differed from the backtest.

## Testnet and real money

1. Put testnet keys in `.env` and run `python -m neptune run --mode testnet`.
2. Live needs all three: a passed holdout, 60 days of paper trading with positive
   Sharpe, and `NEPTUNE_ENABLE_LIVE=yes-real-money`.

**Live trading is currently blocked**, because the holdout failed. The exchange adapter
has only been tested against a mock. If you ever create live keys: futures permission
only, no withdrawals, IP-restricted, one-way position mode, and check that Binance
futures is legal where you live.

## Project layout

```
neptune/
  data/        archive download, parsing, decision-time bars, symbol panel
  research/    universe, signals, weights, backtest, statistics, experiments, Time Machine
  risk/        limits on every target portfolio
  execution/   order planning, paper account, Binance futures adapter
  live/        market data, journal, trading cycle, positions, go-live gate
  api/         read-only dashboard (FastAPI, plain HTML/CSS/JS)
tests/         pytest suite
docs/v2/       protocol, results, architecture, runbook, process, status
docs/legacy/   version 1 results (its code is at tag legacy-v1)
storage/       downloaded data and journals (not committed)
```

Research and live trading build portfolios with the same code, `research/strategy.py`.
See [architecture](docs/v2/ARCHITECTURE.md).

## HTTP API

All `GET`, served on localhost. `mode` is `paper`, `testnet` or `live`.

| Path | Returns |
|---|---|
| `/api/status?mode=` | equity, halt, strategy, unseen-test checks, live blockers |
| `/api/equity?mode=` | equity history |
| `/api/fills?mode=&limit=` | fills, newest first |
| `/api/positions?mode=` | marked positions, exposure, fees |
| `/api/decisions?mode=` | BUY/SELL/HOLD/SKIP per contract |
| `/api/candles?symbol=&interval=&mode=` | candles, funding, your fills, position |
| `/api/holdout` | unseen-test equity and drawdown |
| `/api/timemachine?symbol=&side=&hours=&stake=` | 10,000-path summary |

The dashboard has no login. Do not expose it to a network.

## Testing

```bash
python -m pytest
```

59 tests cover look-ahead, data timing, costs and funding, risk limits, order rounding,
position accounting, the go-live gate, signed requests and the API. The browser code is
only syntax-checked in CI; clicks and layout are not tested automatically.

## Limits

- Fills assume a fixed slippage; no order book or market impact.
- Margin, liquidation and auto-deleveraging are not simulated.
- 34 choices were compared on development data, which inflates those figures.
- Live fetches the 150 most traded contracts, so it can differ slightly from research.
- Testnet sizes orders from mainnet prices and lot sizes.
- Funds held on an exchange can be lost entirely if it fails.

## Troubleshooting

| Problem | Fix |
|---|---|
| Dashboard says "No cycle yet" | run `python -m neptune run --mode paper` |
| Many rows show SKIP | the account is too small; see [account size](#account-size) |
| Cycle says `stale data` | the newest day is missing; check your connection and clock |
| Cycle says `halt in force` | find out why, then `reset-halt` |
| Old page after an update | restart `serve` and refresh the browser |

## Documents
- [Status and next steps](docs/v2/STATUS.md)
- [Results](docs/v2/RESULTS.md)
- [Protocol](docs/v2/PROTOCOL.md)
- [Architecture](docs/v2/ARCHITECTURE.md)
- [Runbook](docs/v2/RUNBOOK.md)
- [Process and errors found](docs/v2/PROCESS.md)
- [Version 1 results](docs/legacy/OLD_RESULTS.md)
- [Security](SECURITY.md)
