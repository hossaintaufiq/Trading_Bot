import type { Route } from "next";
import Link from "next/link";
import { FAQ, FEATURES, PLANS, STEPS } from "./landing-content";
import { CONTACT } from "./lib/contact";

const primary =
  "inline-flex items-center justify-center rounded-full bg-gradient-to-b from-iris-500 to-iris-600 px-6 py-3 text-sm font-semibold text-white shadow-glow transition hover:brightness-110";
const secondary =
  "inline-flex items-center justify-center rounded-full border border-white/10 bg-white/[0.03] px-6 py-3 text-sm font-semibold text-slate-200 transition hover:bg-white/[0.08]";

function Section({ id, title, children }: { id: string; title: string; children: React.ReactNode }) {
  return (
    <section id={id} className="scroll-mt-8 py-14 sm:py-20">
      <h2 className="mb-10 text-center text-2xl font-semibold sm:text-3xl">{title}</h2>
      {children}
    </section>
  );
}

export default function LandingPage() {
  return (
    <div className="mx-auto max-w-6xl px-5">
      <header className="flex items-center justify-between py-5">
        <span className="font-display text-lg font-semibold tracking-wide">NEPTUNE</span>
        <nav className="flex items-center gap-5 text-sm text-slate-400">
          <a href="#features" className="hidden hover:text-slate-100 sm:inline">Features</a>
          <a href="#pricing" className="hover:text-slate-100">Pricing</a>
          <a href="#faq" className="hidden hover:text-slate-100 sm:inline">FAQ</a>
          <Link href="/guide" className="hidden hover:text-slate-100 sm:inline">Guide</Link>
          <Link href="/dashboard" className="hover:text-slate-100">Dashboard</Link>
        </nav>
      </header>

      <main>
        <section className="py-16 text-center sm:py-24">
          <p className="pill mb-6 border border-iris-400/30 bg-iris-500/10 text-iris-300">
            Crypto strategy testing · Practice money only
          </p>
          <h1 className="mx-auto max-w-3xl text-4xl font-semibold leading-tight sm:text-6xl">
            Test your trading idea <span className="curve-underline">before</span> it costs you
          </h1>
          <p className="mx-auto mt-6 max-w-2xl text-base text-slate-400 sm:text-lg">
            NEPTUNE runs your strategy on real market history, takes out the fees, and tells you plainly whether it
            worked.
          </p>
          <div className="mt-9 flex flex-col justify-center gap-3 sm:flex-row">
            <a href="#pricing" className={primary}>See pricing</a>
            <Link href="/dashboard" className={secondary}>Try practice trading</Link>
          </div>
        </section>

        <Section id="features" title="What you get">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {FEATURES.map((f) => (
              <div key={f.title} className="surface p-6">
                <h3 className="mb-2 text-lg font-semibold">{f.title}</h3>
                <p className="text-sm leading-relaxed text-slate-400">{f.text}</p>
              </div>
            ))}
          </div>
        </Section>

        <Section id="how" title="How a strategy report works">
          <ol className="grid gap-4 md:grid-cols-3">
            {STEPS.map((s, i) => (
              <li key={s.title} className="surface p-6">
                <span className="mono-num mb-3 block text-sm text-iris-300">0{i + 1}</span>
                <h3 className="mb-2 text-lg font-semibold">{s.title}</h3>
                <p className="text-sm leading-relaxed text-slate-400">{s.text}</p>
              </li>
            ))}
          </ol>
        </Section>

        <Section id="proof" title="We publish our own failures">
          <div className="surface mx-auto max-w-3xl p-6 sm:p-8">
            <p className="text-center text-slate-300">
              We compared 26 common strategies on 10 coins. The best one from 2020–2024 then lost money.
            </p>
            <div className="mt-6 grid grid-cols-2 gap-4 text-center">
              <div>
                <p className="mono-num text-3xl text-bull sm:text-4xl">+4,393%</p>
                <p className="mt-1 text-xs text-slate-400">2020–2024, the period used to pick it</p>
              </div>
              <div>
                <p className="mono-num text-3xl text-bear sm:text-4xl">−24.8%</p>
                <p className="mt-1 text-xs text-slate-400">2025–2026, afterwards</p>
              </div>
            </div>
            <p className="mt-6 text-center text-xs text-slate-500">
              Historical simulation of a 20-day breakout rule, costs included. 25 of the 26 strategies lost money in the
              later period.
            </p>
          </div>
        </Section>

        <Section id="pricing" title="Pricing">
          <div className="grid gap-4 lg:grid-cols-3">
            {PLANS.map((p) => (
              <div
                key={p.name}
                className={`surface flex flex-col p-7 ${p.featured ? "!border-iris-400/50 shadow-glow" : ""}`}
              >
                <h3 className="text-lg font-semibold">{p.name}</h3>
                <p className="mt-3 font-display text-4xl font-semibold">{p.price}</p>
                <p className="text-xs text-slate-500">{p.unit}</p>
                <p className="mt-4 text-sm text-slate-400">{p.text}</p>
                <ul className="mt-5 flex-1 space-y-2 text-sm text-slate-300">
                  {p.items.map((item) => (
                    <li key={item} className="flex gap-2">
                      <span aria-hidden className="text-iris-300">✓</span>
                      {item}
                    </li>
                  ))}
                </ul>
                <Link href={p.href as Route} className={`mt-7 ${p.featured ? primary : secondary}`}>{p.cta}</Link>
              </div>
            ))}
          </div>
        </Section>

        <Section id="faq" title="Questions">
          <div className="mx-auto max-w-3xl space-y-3">
            {FAQ.map((item) => (
              <details key={item.q} className="surface p-5">
                <summary className="cursor-pointer font-medium">{item.q}</summary>
                <p className="mt-3 text-sm text-slate-400">{item.a}</p>
              </details>
            ))}
          </div>
        </Section>

        <Section id="contact" title="Have an idea to test?">
          <div className="flex flex-col items-center justify-center gap-3 sm:flex-row">
            <a href={`mailto:${CONTACT.email}`} className={primary}>Email us</a>
            <a href={`tel:${CONTACT.phone}`} className={secondary}>Call {CONTACT.phone}</a>
          </div>
          <p className="mt-4 break-all text-center text-sm text-slate-400">{CONTACT.email}</p>
        </Section>
      </main>

      <footer className="border-t border-white/[0.06] py-8 text-center text-xs leading-relaxed text-slate-500">
        NEPTUNE is a research and education tool. It does not execute real trades, manage funds or give financial advice.
        Past results, simulated or real, do not predict future results.
        <div className="mt-3 text-slate-400">{CONTACT.email} · {CONTACT.phone}</div>
      </footer>
    </div>
  );
}
