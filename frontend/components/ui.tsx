import React from "react";

export function PageHeader({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div>
      <h1 className="text-2xl font-semibold text-white sm:text-3xl">{title}</h1>
      <p className="mt-2 max-w-2xl text-sm leading-relaxed text-slate-400">{children}</p>
    </div>
  );
}

export function Stat({ label, value, className = "text-white" }: { label: string; value: string; className?: string }) {
  return (
    <div className="surface p-4 sm:p-5">
      <div className="text-xs uppercase tracking-wide text-slate-500">{label}</div>
      <div className={`mono-num mt-2 text-2xl font-semibold ${className}`}>{value}</div>
    </div>
  );
}

export function Card({ title, aside, children }: { title: string; aside?: React.ReactNode; children: React.ReactNode }) {
  return (
    <section className="surface overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-white/[0.06] px-4 py-3 sm:px-5">
        <h2 className="text-base font-semibold text-white">{title}</h2>
        {aside}
      </div>
      <div className="overflow-x-auto p-4 sm:p-5">{children}</div>
    </section>
  );
}
