"use client";

import { useEffect, useState } from "react";

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

export interface PaperTrade {
  symbol: string; entry_time: string; exit_time: string | null; entry_price: number; exit_price: number;
  qty: number; fees: number; net_pnl: number; reason: "stop" | "target" | "day_end" | "open";
}
export interface WatchRow {
  symbol: string; price: number; buy_above: number | null;
  status: "watching" | "signalled_today" | "no_trade_downtrend" | "waiting_for_data";
}
export interface Activity { signal_id: string; to_state: string; reason: string; timestamp: string }
export interface Snapshot {
  activity: Activity[];
  audit: { explanation: string } | null;
  status: "ok";
  backtest: { design_2019_2022_pct: number; validation_2023_2024_pct: number; final_test_2025_2026_pct: number; passed: boolean };
  forward_start: string; data_through: string; stale: boolean; initial: number; equity: number; net_pnl: number;
  open_trades: number; closed_trades: number; trades: PaperTrade[]; watchlist: WatchRow[];
}
export type DayTrading = Snapshot | { status: "loading" } | { status: "error"; detail: string } | { status: "offline" };

/** Polls the practice day trader: every 5s until it answers, then every minute. */
export function useDayTrading(): DayTrading {
  const [data, setData] = useState<DayTrading>({ status: "loading" });

  useEffect(() => {
    let alive = true;
    const load = () =>
      fetch(`${API}/day-trading`)
        .then((r) => (r.ok ? r.json() : { status: "offline" }))
        .catch(() => ({ status: "offline" }))
        .then((d: DayTrading) => { if (alive) setData(d); });
    load();
    const t = window.setInterval(load, data.status === "ok" ? 60_000 : 5_000);
    return () => { alive = false; window.clearInterval(t); };
  }, [data.status]);

  return data;
}

export const money = (n: number) => "$" + n.toLocaleString("en-US", { maximumFractionDigits: n < 10 ? 4 : 2 });
export const signed = (n: number) => `${n >= 0 ? "+" : "−"}$${Math.abs(n).toFixed(2)}`;
export const pct = (n: number) => `${n >= 0 ? "+" : ""}${n.toFixed(1)}%`;
export const when = (iso: string) => iso.slice(0, 16).replace("T", " ") + " UTC";
export const coin = (s: string) => s.replace("USDT", "");
export const tone = (n: number) => (n > 0 ? "text-bull" : n < 0 ? "text-bear" : "text-slate-300");
