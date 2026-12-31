"""One trading cycle: data -> weights -> risk -> orders -> journal."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from neptune.execution.orders import plan
from neptune.live.store import Store
from neptune.research.strategy import Spec, target_weights
from neptune.risk.limits import Limits, check

HISTORY_DAYS = 200


def latest_targets(panel, spec: Spec) -> dict[str, float]:
    row = target_weights(panel, spec).iloc[-1]
    return {s: float(w) for s, w in row.items() if w == w and abs(w) > 1e-6}


def signal_inputs(panel, symbols) -> dict[str, dict[str, float]]:
    """The two facts the rule looks at, for showing why a contract was chosen."""
    n = 24 // panel.hours
    funding = panel.known_funding.iloc[-7 * n :].sum()
    momentum = panel.close.iloc[-1] / panel.close.iloc[-1 - 30 * n] - 1
    return {s: {"funding_7d": float(funding[s]), "momentum_30d": float(momentum[s])}
            for s in symbols if s in momentum and momentum[s] == momentum[s]}


def _day_start(curve, now: datetime, equity: Decimal) -> Decimal:
    before = [e for t, e in curve if t[:10] < now.date().isoformat()]
    return before[-1] if before else equity


class Runner:
    def __init__(self, market, broker, store: Store, spec: Spec, limits: Limits = Limits()):
        self.market, self.broker, self.store, self.spec, self.limits = market, broker, store, spec, limits

    def cycle(self, now: datetime | None = None, rebalance: bool = True) -> dict:
        """With rebalance=False only marks the account and enforces loss limits."""
        now = now or datetime.now(timezone.utc)
        prices = self.market.prices()
        filters = self.market.filters()
        self.broker.settle(now, prices)
        equity = self.broker.equity(prices)
        if not self.store.equity_curve():
            # The opening balance, so the first cycle's costs show up in the record.
            self.store.record_equity(now - timedelta(seconds=1), equity)
        curve = self.store.equity_curve()
        peak = max([equity, *(e for _, e in curve)])
        positions = self.broker.positions()

        target, data_time = {}, now
        if rebalance:
            symbols = sorted(set(self.market.liquid_symbols(filters)) | (set(positions) & set(filters)))
            panel = self.market.panel(symbols, HISTORY_DAYS, self.spec.hours, now)
            target = latest_targets(panel, self.spec)
            self.store.set("signals", signal_inputs(panel, set(target) | set(positions)))
            # A daily bar is current until the next one is due, so age counts from then.
            data_time = panel.index[-1].to_pydatetime() + timedelta(hours=self.spec.hours)

        decision = check(target, float(equity), float(peak), float(_day_start(curve, now, equity)),
                         data_time, now, self.limits)
        halted, reasons, flatten = decision.halted, list(decision.reasons), decision.flatten
        if self.store.get("halt"):
            halted, flatten = True, True
            reasons.append(f"halt in force: {self.store.get('halt')}")
        elif flatten and "drawdown" in reasons[0]:
            self.store.set("halt", reasons[0])  # stays until reset by hand

        orders = []
        if flatten:
            orders = plan({}, equity, positions, prices, filters)
        elif rebalance and not halted:
            orders = plan(decision.weights, equity, positions, prices, filters)
        for order in orders:
            try:
                self.broker.place(order, now)
            except Exception as exc:  # keep going: one rejection must not strand the rest
                reasons.append(f"order failed {order.symbol}: {exc}")

        equity = self.broker.equity(prices)
        self.store.record_equity(now, equity)
        self.store.record_cycle(now, halted, reasons, decision.weights)
        return {"equity": str(equity), "halted": halted, "reasons": reasons, "orders": len(orders)}
