"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import React, { useEffect, useState } from "react";
import { CONTACT } from "../lib/contact";

const NAV = [
  ["/dashboard", "Overview", "M4 4h6v8H4zM14 4h6v5h-6zM14 13h6v7h-6zM4 16h6v4H4z"],
  ["/day-trading", "Day Trading", "M4 19V5M4 19h16M8 15l4-5 3 3 5-7"],
  ["/live-markets", "Live Market", "M3 12h4l3-8 4 16 3-8h4"],
  ["/guide", "User Guide", "M5 4h10a4 4 0 014 4v12H9a4 4 0 01-4-4zM9 9h6M9 13h6"],
] as const;

function Icon({ d }: { d: string }) {
  return (
    <svg aria-hidden width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d={d} />
    </svg>
  );
}

function Brand() {
  return (
    <Link href="/" className="flex items-center gap-2.5" title="Back to website">
      <span className="grid h-8 w-8 place-items-center rounded-xl bg-gradient-to-br from-iris-400 to-iris-700 font-display text-sm font-bold text-white shadow-glow">N</span>
      <span className="font-display text-lg font-semibold tracking-[0.18em] text-white">NEPTUNE</span>
    </Link>
  );
}

function Sidebar({ path, onNavigate }: { path: string; onNavigate?: () => void }) {
  return (
    <>
      <nav className="mt-8 space-y-1">
        {NAV.map(([href, label, icon]) => {
          const active = path === href;
          return (
            <Link key={href} href={href} onClick={onNavigate} aria-current={active ? "page" : undefined}
              className={`flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${active
                ? "bg-iris-500/15 text-white"
                : "text-slate-400 hover:bg-white/[0.04] hover:text-slate-100"}`}>
              <Icon d={icon} />
              {label}
            </Link>
          );
        })}
      </nav>
      <div className="mt-auto space-y-3">
        <div className="surface p-3 text-xs leading-relaxed text-slate-400">
          <div className="mb-1 font-semibold text-slate-200">Need help?</div>
          <a href={`mailto:${CONTACT.email}`} className="block break-all text-[11px] hover:text-white">{CONTACT.email}</a>
          <a href={`tel:${CONTACT.phone}`} className="mt-1 block hover:text-white">{CONTACT.phone}</a>
        </div>
        <Link href="/" onClick={onNavigate} className="block px-3 text-xs text-slate-500 hover:text-slate-200">← Back to website</Link>
      </div>
    </>
  );
}

/** Dashboard shell: sidebar on desktop, drawer on mobile, top bar with a Back button everywhere. */
export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const path = usePathname();
  const router = useRouter();
  const [open, setOpen] = useState(false);
  useEffect(() => setOpen(false), [path]);
  useEffect(() => {
    document.body.style.overflow = open ? "hidden" : "";
    return () => { document.body.style.overflow = ""; };
  }, [open]);

  // With no earlier page (opened directly), Back goes to the overview, or the website from there.
  const back = () => {
    if (window.history.length > 1) router.back();
    else router.push(path === "/dashboard" ? "/" : "/dashboard");
  };
  const title = NAV.find(([href]) => href === path)?.[1] ?? "Dashboard";

  return (
    <div className="min-h-screen lg:flex">
      <aside className="sticky top-0 hidden h-screen w-64 shrink-0 flex-col border-r border-white/[0.06] bg-black/20 p-5 backdrop-blur-md lg:flex">
        <Brand />
        <Sidebar path={path} />
      </aside>

      <div className={`fixed inset-0 z-50 lg:hidden ${open ? "" : "invisible"}`}>
        <div onClick={() => setOpen(false)} className="absolute inset-0 bg-black/60 backdrop-blur-sm" />
        <aside className="absolute inset-y-0 left-0 flex w-[82%] max-w-xs flex-col border-r border-white/10 bg-[#0d0d18] p-5">
          <div className="flex items-center justify-between">
            <Brand />
            <button onClick={() => setOpen(false)} aria-label="Close menu" className="grid h-9 w-9 place-items-center rounded-lg text-slate-400 hover:bg-white/5">✕</button>
          </div>
          <Sidebar path={path} onNavigate={() => setOpen(false)} />
        </aside>
      </div>

      <div className="min-w-0 flex-1">
        <header className="sticky top-0 z-40 flex items-center gap-3 border-b border-white/[0.06] bg-[#0a0a12]/85 px-4 py-3 backdrop-blur-xl sm:px-6">
          <button onClick={() => setOpen(true)} aria-label="Open menu" aria-expanded={open}
            className="grid h-9 w-9 place-items-center rounded-lg border border-white/10 bg-white/[0.04] lg:hidden">
            <Icon d="M4 7h16M4 12h16M4 17h16" />
          </button>
          <button onClick={back}
            className="flex h-9 items-center gap-1.5 rounded-lg border border-white/10 bg-white/[0.04] px-3 text-sm text-slate-200 transition hover:bg-white/[0.09]">
            <Icon d="M15 5l-7 7 7 7" />
            Back
          </button>
          <span className="truncate text-sm font-medium text-slate-300">{title}</span>
          <span className="pill ml-auto shrink-0 border border-gold/30 bg-gold/10 text-gold">Practice money</span>
        </header>
        <main className="animate-fade-in">{children}</main>
      </div>
    </div>
  );
}
