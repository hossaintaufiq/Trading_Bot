"use client";

import React, { useEffect, useState } from "react";

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

interface PaperTrade {
  symbol: string; entry_time: string; exit_time: string | null; entry_price: number; exit_price: number;
  qty: number; fees: number; net_pnl: number; reason: "stop" | "target" | "day_end" | "open";
}
interface WatchRow {
  symbol: string; price: number; buy_above: number | null;
  status: "watching" | "signalled_today" | "no_trade_downtrend" | "waiting_for_data";
}
interface Activity { signal_id: string; to_state: string; reason: string; timestamp: string }
interface Snapshot {
  activity: Activity[];
  audit: { explanation: string } | null;
  status: "ok";
  backtest: { design_2019_2022_pct: number; validation_2023_2024_pct: number; final_test_2025_2026_pct: number; passed: boolean };
  forward_start: string; data_through: string; stale: boolean; initial: number; equity: number; net_pnl: number;
  open_trades: number; closed_trades: number; trades: PaperTrade[]; watchlist: WatchRow[];
}
type Response = Snapshot | { status: "loading" } | { status: "error"; detail: string } | { status: "offline" };

const STATUS_TEXT: Record<WatchRow["status"], string> = {
  watching: "Watching for a breakout",
  signalled_today: "Signal fired today",
  no_trade_downtrend: "Skipping: downtrend",
  waiting_for_data: "Waiting for today's first candle",
};
const REASON_TEXT: Record<PaperTrade["reason"], string> = {
  stop: "Stop loss", target: "Profit target", day_end: "End of day", open: "Still open",
};

const money = (n: number) => "$" + n.toLocaleString(undefined, { maximumFractionDigits: n < 10 ? 4 : 2 });
const signed = (n: number) => `${n >= 0 ? "+" : "−"}$${Math.abs(n).toFixed(2)}`;
const pct = (n: number) => `${n >= 0 ? "+" : ""}${n.toFixed(1)}%`;
const when = (iso: string) => iso.slice(0, 16).replace("T", " ") + " UTC";
const coin = (s: string) => s.replace("USDT", "");
const tone = (n: number) => (n > 0 ? "text-bull" : n < 0 ? "text-bear" : "text-slate-300");

function Stat({ label, value, className = "text-white" }: { label: string; value: string; className?: string }) {
  return (
    <div className="surface p-4">
      <div className="text-xs text-slate-400">{label}</div>
      <div className={`mt-1 text-xl font-semibold ${className}`}>{value}</div>
    </div>
  );
}

export default function DayTradingPage() {
  const [data, setData] = useState<Response>({ status: "loading" });

  useEffect(() => {
    let alive = true;
    const load = () =>
      fetch(`${API}/day-trading`)
        .then((r) => (r.ok ? r.json() : { status: "offline" }))
        .catch(() => ({ status: "offline" }))
        .then((d: Response) => { if (alive) setData(d); });
    load();
    const t = window.setInterval(load, data.status === "ok" ? 60_000 : 5_000);
    return () => { alive = false; window.clearInterval(t); };
  }, [data.status]);

  return (
    <div className="mx-auto max-w-6xl space-y-5 p-4 sm:p-6 lg:p-8">
      <div>
        <h1 className="text-2xl font-semibold sm:text-3xl"><span className="curve-underline">Day Trading (practice)</span></h1>
        <p className="mt-2 max-w-2xl text-sm text-slate-400">
          Buys a coin when it breaks out strongly during the day, and always sells before the day ends (UTC).
          No real money is used.
        </p>
      </div>

      <div role="alert" className="rounded-2xl border border-bear/30 bg-bear/10 p-4 text-sm leading-relaxed text-bear">
        <b>This strategy is not proven to make money. Do not copy it with real money.</b> In testing it made +68.6% on
        2019–2022 and +6.7% on 2023–2024, then <b>lost 11.5%</b> on 2025–2026, the data it had never seen.
      </div>

      {data.status === "loading" && <p className="text-sm text-slate-400">Loading market data…</p>}
      {data.status === "offline" && <p className="text-sm text-bear">Cannot reach the backend. Start it on port 8000.</p>}
      {data.status === "error" && <p className="text-sm text-bear">Could not load market data ({data.detail}). Retrying.</p>}

      {data.status === "ok" && (
        <>
          {data.stale && <p className="text-sm text-gold">Market data is out of date. Last update: {when(data.data_through)}.</p>}
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <Stat label="Practice balance" value={money(data.equity)} />
            <Stat label={`Profit / loss since ${data.forward_start}`} value={signed(data.net_pnl)} className={tone(data.net_pnl)} />
            <Stat label="Open trades" value={String(data.open_trades)} />
            <Stat label="Finished trades" value={String(data.closed_trades)} />
          </div>

          <section className="surface overflow-x-auto p-4">
            <h2 className="mb-3 text-base font-semibold text-white">Today&apos;s watchlist</h2>
            <table className="w-full min-w-[480px] text-left text-sm">
              <thead className="text-xs text-slate-500">
                <tr><th className="py-1">Coin</th><th>Price</th><th>Buys above</th><th>Status</th></tr>
              </thead>
              <tbody>
                {data.watchlist.map((w) => (
                  <tr key={w.symbol} className="border-t border-white/[0.06]">
                    <td className="py-2 font-medium text-white">{coin(w.symbol)}</td>
                    <td>{money(w.price)}</td>
                    <td>{w.buy_above === null ? "—" : money(w.buy_above)}</td>
                    <td className={w.status === "signalled_today" ? "text-bull" : "text-slate-400"}>{STATUS_TEXT[w.status]}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>

          <section className="surface overflow-x-auto p-4">
            <h2 className="mb-3 text-base font-semibold text-white">Practice trades</h2>
            {data.trades.length === 0 ? (
              <p className="text-sm text-slate-400">
                No trades yet. The agent started on {data.forward_start} and only buys when a coin breaks out.
              </p>
            ) : (
              <table className="w-full min-w-[560px] text-left text-sm">
                <thead className="text-xs text-slate-500">
                  <tr><th className="py-1">Coin</th><th>Bought</th><th>Buy price</th><th>Sell / current</th><th>Result after fees</th><th>Why it ended</th></tr>
                </thead>
                <tbody>
                  {data.trades.map((t) => (
                    <tr key={`${t.symbol}-${t.entry_time}`} className="border-t border-white/[0.06]">
                      <td className="py-2 font-medium text-white">{coin(t.symbol)}</td>
                      <td className="text-slate-400">{when(t.entry_time)}</td>
                      <td>{money(t.entry_price)}</td>
                      <td>{money(t.exit_price)}</td>
                      <td className={tone(t.net_pnl)}>{signed(t.net_pnl)}</td>
                      <td className="text-slate-400">{REASON_TEXT[t.reason]}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </section>

          <section className="surface p-4">
            <h2 className="mb-1 text-base font-semibold text-white">What the agents did</h2>
            {data.audit && <p className="mb-3 text-sm text-slate-400">Auditor: {data.audit.explanation}</p>}
            {data.activity.length === 0 ? (
              <p className="text-sm text-slate-400">Nothing yet. Steps appear here when a coin signals a trade.</p>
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
          </section>

          <p className="pb-6 text-xs leading-relaxed text-slate-500">
            Backtest: design {pct(data.backtest.design_2019_2022_pct)}, validation {pct(data.backtest.validation_2023_2024_pct)},
            final test {pct(data.backtest.final_test_2025_2026_pct)}. Updated through {when(data.data_through)}. Fees and
            slippage are included. Each trade risks at most 0.5% of the balance, with at most 2 open at once.
          </p>
        </>
      )}
    </div>
  );
}
