"use client";

import Link from "next/link";
import React from "react";
import DataStatus from "@/components/DataStatus";
import { coin, money, signed, tone, useDayTrading } from "@/components/dayTrading";
import { Card, PageHeader, Stat } from "@/components/ui";

const SHORTCUTS = [
  { href: "/day-trading", title: "Day Trading", text: "Practice trades that open and close the same day, on 10 coins." },
  { href: "/live-markets", title: "Live Market", text: "Live charts for Bitcoin, Ethereum and BNB with the agent's buys and sells." },
  { href: "/guide", title: "User Guide", text: "New here? Learn what every number and button means." },
] as const;

export default function OverviewPage() {
  const data = useDayTrading();

  return (
    <div className="mx-auto max-w-6xl space-y-6 p-4 sm:p-6 lg:p-8">
      <PageHeader title="Overview">
        Your practice account at a glance. Everything here uses pretend money.
      </PageHeader>

      <DataStatus data={data} />

      {data.status === "ok" && (
        <>
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <Stat label="Practice balance" value={money(data.equity)} />
            <Stat label="Profit / loss" value={signed(data.net_pnl)} className={tone(data.net_pnl)} />
            <Stat label="Open trades" value={String(data.open_trades)} />
            <Stat label="Finished trades" value={String(data.closed_trades)} />
          </div>

          <Card title="Markets today" aside={<Link href="/day-trading" className="text-sm text-iris-300 hover:text-white">View details →</Link>}>
            <div className="grid grid-cols-2 gap-2 sm:grid-cols-5">
              {data.watchlist.map((w) => (
                <div key={w.symbol} className="rounded-xl border border-white/[0.06] bg-white/[0.02] p-3">
                  <div className="text-sm font-semibold text-white">{coin(w.symbol)}</div>
                  <div className="mono-num text-sm text-slate-300">{money(w.price)}</div>
                  <div className={`mt-1 text-xs ${w.status === "signalled_today" ? "text-bull" : "text-slate-500"}`}>
                    {w.status === "no_trade_downtrend" ? "Downtrend" : w.status === "signalled_today" ? "Signal" : w.status === "watching" ? "Watching" : "Waiting"}
                  </div>
                </div>
              ))}
            </div>
          </Card>
        </>
      )}

      <div className="grid gap-3 md:grid-cols-3">
        {SHORTCUTS.map((s) => (
          <Link key={s.href} href={s.href} className="surface block p-5 transition hover:border-iris-400/40 hover:bg-white/[0.04]">
            <div className="font-semibold text-white">{s.title} →</div>
            <p className="mt-1.5 text-sm leading-relaxed text-slate-400">{s.text}</p>
          </Link>
        ))}
      </div>
    </div>
  );
}
