import type { Metadata } from "next";
import Link from "next/link";
import React from "react";
import { Card, PageHeader } from "@/components/ui";
import { CONTACT } from "../../lib/contact";

export const metadata: Metadata = { title: "User Guide — NEPTUNE" };

const START = [
  ["Open the Overview", "It shows your practice balance and what each market is doing. You start with $1,000 of pretend money."],
  ["Watch Day Trading", "The agent checks 10 coins on its own. You do not need to press anything."],
  ["Look at Live Market", "Pick Bitcoin, Ethereum or BNB to see its chart. Choose Daily to see where the agent bought and sold."],
  ["Come back later", "Trades appear only when the market gives a signal. Several days with no trades is normal."],
];

const WORDS = [
  ["Practice balance", "Your pretend money, including the result of finished and open trades."],
  ["Profit / loss", "How much the balance has gone up or down, after fees."],
  ["Open trade", "A coin the agent has bought and not yet sold."],
  ["Buys above", "The price a coin must reach before the day trader buys it."],
  ["Skipping: downtrend", "The coin has been falling, so the agent will not buy it."],
  ["Stop loss", "The agent sold because the price fell too far. This limits the loss."],
  ["Profit target", "The agent sold because the price reached its goal."],
  ["End of day", "The day trader sells everything before the day ends (midnight UTC)."],
  ["Rejected", "A signal appeared but a safety rule blocked the trade."],
];

const HELP = [
  ["The page says it cannot reach the server", "The backend is not running. Start it on port 8000; the page reconnects by itself."],
  ["It stays on loading", "The first load downloads market data and can take a minute. Check your internet connection."],
  ["There are no trades", "Nothing is wrong. The agent waits for a signal and skips coins that are falling."],
  ["Can I use real money?", "No. NEPTUNE cannot place real orders, and its strategies have not been shown to make money."],
];

export default function GuidePage() {
  return (
    <div className="mx-auto max-w-3xl space-y-5 p-4 sm:p-6 lg:p-8">
      <PageHeader title="User Guide">
        How to use NEPTUNE in a few minutes. It is a practice tool: no real money is ever used.
      </PageHeader>

      <Card title="Getting started">
        <ol className="space-y-4">
          {START.map(([title, text], i) => (
            <li key={title} className="flex gap-3">
              <span className="grid h-7 w-7 shrink-0 place-items-center rounded-full bg-iris-500/20 text-sm font-semibold text-iris-300">{i + 1}</span>
              <div>
                <div className="font-medium text-white">{title}</div>
                <p className="text-sm leading-relaxed text-slate-400">{text}</p>
              </div>
            </li>
          ))}
        </ol>
        <Link href="/dashboard" className="mt-5 inline-block text-sm text-iris-300 hover:text-white">Go to the Overview →</Link>
      </Card>

      <Card title="What the words mean">
        <dl className="divide-y divide-white/[0.06]">
          {WORDS.map(([word, meaning]) => (
            <div key={word} className="grid gap-1 py-2.5 sm:grid-cols-[11rem_1fr]">
              <dt className="text-sm font-medium text-white">{word}</dt>
              <dd className="text-sm text-slate-400">{meaning}</dd>
            </div>
          ))}
        </dl>
      </Card>

      <Card title="Safety rules the day trader follows">
        <ul className="list-disc space-y-1.5 pl-5 text-sm text-slate-400">
          <li>Risks at most 0.5% of the balance on one trade.</li>
          <li>Holds at most 2 trades at the same time.</li>
          <li>Stops opening trades after losing 2% in a day.</li>
          <li>Stops trading if the balance falls 5% from its highest point.</li>
        </ul>
        <p className="mt-3 text-sm text-slate-500">These apply to Day Trading only. The Live Market agent does not use them.</p>
      </Card>

      <Card title="Problems and questions">
        <div className="space-y-2">
          {HELP.map(([q, a]) => (
            <details key={q} className="rounded-xl border border-white/[0.06] p-3">
              <summary className="cursor-pointer text-sm font-medium text-white">{q}</summary>
              <p className="mt-2 text-sm text-slate-400">{a}</p>
            </details>
          ))}
        </div>
      </Card>

      <Card title="Contact">
        <p className="text-sm text-slate-400">Email <a href={`mailto:${CONTACT.email}`} className="break-all text-iris-300 hover:text-white">{CONTACT.email}</a></p>
        <p className="mt-1 text-sm text-slate-400">Phone <a href={`tel:${CONTACT.phone}`} className="text-iris-300 hover:text-white">{CONTACT.phone}</a></p>
      </Card>
    </div>
  );
}
