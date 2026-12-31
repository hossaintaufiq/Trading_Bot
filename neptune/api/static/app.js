const $ = (id) => document.getElementById(id);
const esc = (v) => String(v).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const rows = (head, body) =>
  body.length
    ? `<tr>${head.map((h) => `<th>${h}</th>`).join("")}</tr>` +
      body.map((r) => `<tr>${r.map((c) => `<td>${esc(c)}</td>`).join("")}</tr>`).join("")
    : "<tr><td>Nothing yet.</td></tr>";
const tile = (label, value) => `<div class="tile"><span>${label}</span><strong>${esc(value)}</strong></div>`;
const get = async (url) => {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  return r.json();
};

function chart(points) {
  const box = $("chart");
  if (points.length < 2) { box.textContent = "The chart appears after two cycles."; return; }
  const W = 900, H = 260, L = 64, R = 8, T = 8, B = 24;
  const t = points.map((p) => Date.parse(p.time)), v = points.map((p) => p.equity);
  const lo = Math.min(...v), hi = Math.max(...v), pad = (hi - lo || 1) * 0.1;
  const x = (i) => L + ((t[i] - t[0]) / (t[t.length - 1] - t[0] || 1)) * (W - L - R);
  const y = (e) => T + (1 - (e - lo + pad) / (hi - lo + 2 * pad)) * (H - T - B);
  const grid = [lo, (lo + hi) / 2, hi]
    .map((g) => `<line x1="${L}" x2="${W - R}" y1="${y(g)}" y2="${y(g)}" stroke="var(--line)"/>
      <text x="${L - 6}" y="${y(g) + 4}" text-anchor="end">${g.toFixed(2)}</text>`).join("");
  const path = v.map((e, i) => `${i ? "L" : "M"}${x(i)},${y(e)}`).join("");
  box.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Equity over time">${grid}
    <path d="${path}" fill="none" stroke="var(--series)" stroke-width="2" stroke-linejoin="round"/>
    <line id="cross" y1="${T}" y2="${H - B}" stroke="var(--muted)" visibility="hidden"/>
    <circle id="dot" r="4" fill="var(--series)" stroke="var(--bg)" stroke-width="2" visibility="hidden"/>
    <text x="${L}" y="${H - 6}">${points[0].time.slice(0, 10)}</text>
    <text x="${W - R}" y="${H - 6}" text-anchor="end">${points[points.length - 1].time.slice(0, 10)}</text></svg>
    <div id="tip" aria-live="polite">&nbsp;</div>`;
  const svg = box.querySelector("svg"), cross = $("cross"), dot = $("dot");
  svg.addEventListener("pointermove", (ev) => {
    const r = svg.getBoundingClientRect(), px = ((ev.clientX - r.left) / r.width) * W;
    let i = 0;
    for (let k = 1; k < v.length; k++) if (Math.abs(x(k) - px) < Math.abs(x(i) - px)) i = k;
    cross.setAttribute("x1", x(i)); cross.setAttribute("x2", x(i));
    dot.setAttribute("cx", x(i)); dot.setAttribute("cy", y(v[i]));
    cross.setAttribute("visibility", "visible"); dot.setAttribute("visibility", "visible");
    $("tip").textContent = `${points[i].time.slice(0, 16).replace("T", " ")} UTC: ${v[i].toFixed(2)} USDT`;
  });
}

async function load() {
  const mode = $("mode").value;
  try {
    const [s, eq, fills] = await Promise.all(
      ["status", "equity", "fills"].map((n) => get(`/api/${n}?mode=${mode}`)));
    const change = s.equity ? `${((s.equity / s.start - 1) * 100).toFixed(2)}%` : "–";
    const h = s.holdout;
    $("tiles").innerHTML =
      tile("Equity (USDT)", s.equity ? Number(s.equity).toFixed(2) : "–") +
      tile("Since start", change) +
      tile("Holdout test", h ? (h.passed ? "✓ Passed" : "✗ Failed") : "Not run") +
      tile("Holdout Sharpe", h ? h.summary.sharpe.toFixed(2) : "–");
    $("banner").textContent = s.halt ? `⚠ Trading halted: ${s.halt}`
      : h && !h.passed ? "⚠ This strategy failed its holdout test. Paper trading only." : "";
    chart(eq);
    $("equity-table").innerHTML = rows(["Time (UTC)", "Equity"], eq.map((p) => [p.time.slice(0, 16), p.equity.toFixed(2)]));
    const target = Object.entries(s.last_cycle?.target ?? {}).sort((a, b) => b[1] - a[1]);
    $("target").innerHTML = rows(["Contract", "Side", "Weight"],
      target.map(([k, w]) => [k, w > 0 ? "Long" : "Short", `${(Math.abs(w) * 100).toFixed(2)}%`]));
    $("fills").innerHTML = rows(["Time (UTC)", "Contract", "Quantity", "Price"],
      fills.map((f) => [f.time.slice(0, 16), f.symbol, f.quantity, Number(f.price).toPrecision(6)]));
    $("blockers").innerHTML = s.live_blockers.map((b) => `<li>${esc(b)}</li>`).join("") || "<li>Nothing: all conditions are met.</li>";
  } catch (err) {
    $("banner").textContent = `⚠ Could not load data: ${err.message}`;
  }
}
$("mode").addEventListener("change", load);
load();
setInterval(load, 60000);
