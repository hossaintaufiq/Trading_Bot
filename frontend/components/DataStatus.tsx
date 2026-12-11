import React from "react";
import type { DayTrading } from "./dayTrading";

/** What to show while there is no market data yet. */
export default function DataStatus({ data }: { data: DayTrading }) {
  if (data.status === "ok") return null;
  const message =
    data.status === "loading" ? "Loading market data. The first load can take a minute."
    : data.status === "offline" ? "Cannot reach the server. Start the backend on port 8000 and this page will reconnect."
    : `Could not load market data (${data.detail}). Retrying.`;
  return (
    <div role="status" className="surface flex items-center gap-3 p-5 text-sm text-slate-300">
      <span className={`status-dot ${data.status === "loading" ? "idle animate-pulse" : "error"}`} />
      {message}
    </div>
  );
}
