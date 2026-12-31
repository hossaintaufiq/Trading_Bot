"""Command line: run cycles, watch limits, reset a halt, check the live gate.

python -m neptune run --mode paper            one rebalance now
python -m neptune daemon --mode paper         rebalance daily at 01:05 UTC, check limits hourly
python -m neptune status --mode paper
python -m neptune gate
python -m neptune reset-halt --mode paper
python -m neptune serve                       dashboard on http://127.0.0.1:8000
"""
import argparse
import json
import os
import time
from datetime import datetime, timedelta, timezone

from neptune import settings
from neptune.execution.binance import BinanceBroker
from neptune.execution.broker import PaperBroker
from neptune.live import gate
from neptune.live.market import Market
from neptune.live.runner import Runner
from neptune.live.store import Store
from neptune.research.strategy import Spec


def load_spec() -> Spec:
    path = gate.RESULTS / "selection.json"
    if not path.exists():
        raise SystemExit("no selected strategy; run python -m neptune.research.select")
    return Spec(**json.loads(path.read_text()))


def build_runner(mode: str) -> Runner:
    market, store, spec = Market(), Store(settings.journal(mode)), load_spec()
    if mode == "paper":
        return Runner(market, PaperBroker(store, market, settings.starting_cash()), store, spec)
    if mode == "live":
        blockers = gate.blockers(Store(settings.journal("paper")))
        if blockers:
            raise SystemExit("live trading is blocked:\n  - " + "\n  - ".join(blockers))
    broker = BinanceBroker(os.environ.get("BINANCE_API_KEY", ""), os.environ.get("BINANCE_API_SECRET", ""),
                           store, live=mode == "live")
    broker.check_account()
    return Runner(market, broker, store, spec)


def next_wake(now: datetime, hours: int) -> tuple[datetime, bool]:
    """Next five-past-the-hour; True when it is a rebalance (one hour after a period boundary)."""
    t = now.replace(minute=5, second=0, microsecond=0)
    if t <= now:
        t += timedelta(hours=1)
    return t, (t.hour - 1) % hours == 0


def daemon(mode: str) -> None:
    runner = build_runner(mode)
    while True:
        wake, rebalance = next_wake(datetime.now(timezone.utc), runner.spec.hours)
        time.sleep(max(0.0, (wake - datetime.now(timezone.utc)).total_seconds()))
        try:
            print(wake.isoformat(), json.dumps(runner.cycle(rebalance=rebalance)), flush=True)
        except Exception as exc:  # a network fault must not end the process
            print(wake.isoformat(), f"cycle failed: {exc!r}", flush=True)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="neptune")
    ap.add_argument("command", choices=["run", "daemon", "status", "gate", "reset-halt", "serve"])
    ap.add_argument("--mode", choices=["paper", "testnet", "live"], default="paper")
    args = ap.parse_args(argv)
    settings.load_env()
    if args.command == "run":
        print(json.dumps(build_runner(args.mode).cycle(), indent=1))
    elif args.command == "daemon":
        daemon(args.mode)
    elif args.command == "status":
        store = Store(settings.journal(args.mode))
        curve = store.equity_curve()
        print(json.dumps({"equity": str(curve[-1][1]) if curve else None, "halt": store.get("halt"),
                          "last_cycle": store.last_cycle()}, indent=1))
    elif args.command == "gate":
        blockers = gate.blockers(Store(settings.journal("paper")))
        print("\n".join(blockers) if blockers else "all conditions met")
    elif args.command == "reset-halt":
        Store(settings.journal(args.mode)).set("halt", None)
        print("halt cleared")
    else:
        import uvicorn

        uvicorn.run("neptune.api.app:app", host="127.0.0.1", port=8000)


if __name__ == "__main__":
    main()
