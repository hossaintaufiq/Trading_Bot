"use client";

import React from "react";
import DataStatus from "@/components/DataStatus";
import {
  type PaperTrade, type WatchRow, coin, money, pct, signed, tone, useDayTrading, when,
} from "@/components/dayTrading";
import { Card, PageHeader, Stat } from "@/components/ui";

const STATUS: Record<WatchRow["status"], [string, string]> = {
  watching: ["Watching for a breakout", "bg-iris-500/15 text-iris-300"],
  signalled_today: ["Signal fired today", "bg-bull/15 text-bull"],
  no_trade_downtrend: ["Skipping: downtrend", "bg-white/[0.06] text-slate-400"],
  waiting_for_data: ["Waiting for data", "bg-gold/10 text-gold"],
};
const REASON_TEXT: Record<PaperTrade["reason"], string> = {
  stop: "Stop loss", target: "Profit target", day_end: "End of day", open: "Still open",
};
const th = "pb-2 text-xs font-medium uppercase tracking-wide text-slate-500";

export default function DayTradingPage() {
  const data = useDayTrading();

  return (
    <div className="mx-auto max-w-6xl space-y-5 p-4 sm:p-6 lg:p-8">
      <PageHeader title="Day Trading">
        Buys a coin when it breaks out strongly during the day, and always sells before the day ends (UTC).
      </PageHeader>

      <div role="alert" className="rounded-2xl border border-bear/30 bg-bear/10 p-4 text-sm leading-relaxed text-bear">
        <b>This strategy is not proven to make money. Do not copy it with real money.</b> In testing it made +68.6% on
        2019–2022 and +6.7% on 2023–2024, then <b>lost 11.5%</b> on 2025–2026, the data it had never seen.
      </div>

      <DataStatus data={data} />

      {data.status === "ok" && (
        <>
          {data.stale && <p className="text-sm text-gold">Market data is out of date. Last update: {when(data.data_through)}.</p>}
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <Stat label="Practice balance" value={money(data.equity)} />
            <Stat label="Profit / loss" value={signed(data.net_pnl)} className={tone(data.net_pnl)} />
            <Stat label="Open trades" value={String(data.open_trades)} />
            <Stat label="Finished trades" value={String(data.closed_trades)} />
          </div>

          <Card title="Today's watchlist" aside={<span className="text-xs text-slate-500">Updated {when(data.data_through)}</span>}>
            <table className="w-full min-w-[480px] text-left text-sm">
              <thead>
                <tr><th className={th}>Coin</th><th className={th}>Price</th><th className={th}>Buys above</th><th className={th}>Status</th></tr>
              </thead>
              <tbody>
                {data.watchlist.map((w) => (
                  <tr key={w.symbol} className="border-t border-white/[0.06]">
                    <td className="py-2.5 font-semibold text-white">{coin(w.symbol)}</td>
                    <td className="mono-num">{money(w.price)}</td>
                    <td className="mono-num text-slate-400">{w.buy_above === null ? "—" : money(w.buy_above)}</td>
                    <td><span className={`pill ${STATUS[w.status][1]}`}>{STATUS[w.status][0]}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>

          <Card title="Practice trades" aside={<span className="text-xs text-slate-500">Since {data.forward_start}</span>}>
            {data.trades.length === 0 ? (
              <p className="py-4 text-center text-sm text-slate-400">
                No trades yet. The agent only buys when a coin breaks out.
              </p>
            ) : (
              <table className="w-full min-w-[560px] text-left text-sm">
                <thead>
                  <tr>
                    {["Coin", "Bought", "Buy price", "Sell / current", "Result after fees", "Why it ended"].map((h) => (
                      <th key={h} className={th}>{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {data.trades.map((t) => (
                    <tr key={`${t.symbol}-${t.entry_time}`} className="border-t border-white/[0.06]">
                      <td className="py-2.5 font-semibold text-white">{coin(t.symbol)}</td>
                      <td className="text-slate-400">{when(t.entry_time)}</td>
                      <td className="mono-num">{money(t.entry_price)}</td>
                      <td className="mono-num">{money(t.exit_price)}</td>
                      <td className={`mono-num ${tone(t.net_pnl)}`}>{signed(t.net_pnl)}</td>
                      <td className="text-slate-400">{REASON_TEXT[t.reason]}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </Card>

          <Card title="What the agents did">
            {data.audit && <p className="mb-3 text-sm text-slate-400">Auditor: {data.audit.explanation}</p>}
            {data.activity.length === 0 ? (
              <p className="py-4 text-center text-sm text-slate-400">Nothing yet. Steps appear here when a coin signals a trade.</p>
            ) : (
              <ul className="space-y-1.5 text-sm">
                {data.activity.map((a) => (
                  <li key={`${a.signal_id}-${a.to_state}`} className="flex flex-col gap-0.5 border-t border-white/[0.06] pt-1.5 sm:flex-row sm:gap-3">
                    <span className="shrink-0 text-xs text-slate-500">{when(a.timestamp)}</span>
                    <span className={`shrink-0 text-xs font-medium ${a.to_state === "REJECTED" ? "text-bear" : "text-slate-300"}`}>
                      {a.to_state.replaceAll("_", " ")}
                    </span>
                    <span className="text-slate-400">{coin(a.signal_id.split(":")[1] ?? "")} · {a.reason}</span>
                  </li>
                ))}
              </ul>
            )}
          </Card>

          <p className="pb-6 text-xs leading-relaxed text-slate-500">
            Backtest: design {pct(data.backtest.design_2019_2022_pct)}, validation {pct(data.backtest.validation_2023_2024_pct)},
            final test {pct(data.backtest.final_test_2025_2026_pct)}. Fees and slippage are included. Each trade risks at
            most 0.5% of the balance, with at most 2 open at once.
          </p>
        </>
      )}
    </div>
  );
}
