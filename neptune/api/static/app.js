// Shared helpers, account summary, watchlist, positions, performance and tabs.
const $ = (id) => document.getElementById(id);
const esc = (v) => String(v).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const tile = (label, value, cls = "") => `<div class="tile"><span>${label}</span><strong class="${cls}">${esc(value)}</strong></div>`;
const money = (v) => `${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(2)}`;
const tone = (v) => (v > 0 ? "up" : v < 0 ? "down" : "");
const price = (v) => Number(v).toLocaleString("en-US", { maximumSignificantDigits: 6 });
const table = (head, body) =>
  body.length
    ? `<tr>${head.map((h) => `<th>${h}</th>`).join("")}</tr>${body.map((r) => `<tr>${r.join("")}</tr>`).join("")}`
    : "<tr><td>Nothing yet.</td></tr>";
const cell = (v, cls = "") => `<td class="${cls}">${v}</td>`;
const symbolButton = (s, side) => `<button class="link" data-symbol="${esc(s)}" data-side="${side}">${esc(s)}</button>`;
const get = async (url) => {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  return r.json();
};
let positionData = { rows: [] }, opened = false;

function lineChart(id, points, key, unit) {
  const box = $(id);
  if (points.length < 2) { box.textContent = "The chart appears after two cycles."; return; }
  const W = 700, H = 230, L = 64, R = 8, T = 8, B = 22;
  const t = points.map((p) => Date.parse(p.time)), v = points.map((p) => p[key]);
  const lo = Math.min(...v), hi = Math.max(...v), pad = (hi - lo || 1) * 0.1;
  const x = (i) => L + ((t[i] - t[0]) / (t[t.length - 1] - t[0] || 1)) * (W - L - R);
  const y = (e) => T + (1 - (e - lo + pad) / (hi - lo + 2 * pad)) * (H - T - B);
  const grid = [lo, (lo + hi) / 2, hi].map((g) => `<line x1="${L}" x2="${W - R}" y1="${y(g)}" y2="${y(g)}" stroke="var(--line)"/>
    <text x="${L - 6}" y="${y(g) + 4}" text-anchor="end">${g.toFixed(2)}</text>`).join("");
  box.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${unit} over time">${grid}
    <path d="${v.map((e, i) => `${i ? "L" : "M"}${x(i)},${y(e)}`).join("")}" fill="none" stroke="var(--series)" stroke-width="2"/>
    <line class="cross" y1="${T}" y2="${H - B}" stroke="var(--muted)" visibility="hidden"/>
    <text x="${L}" y="${H - 6}">${points[0].time.slice(0, 10)}</text>
    <text x="${W - R}" y="${H - 6}" text-anchor="end">${points[points.length - 1].time.slice(0, 10)}</text></svg>
    <div class="note">&nbsp;</div>`;
  const svg = box.querySelector("svg"), cross = box.querySelector(".cross"), tip = box.querySelector(".note");
  svg.addEventListener("pointermove", (ev) => {
    const r = svg.getBoundingClientRect(), px = ((ev.clientX - r.left) / r.width) * W;
    let i = 0;
    for (let k = 1; k < v.length; k++) if (Math.abs(x(k) - px) < Math.abs(x(i) - px)) i = k;
    cross.setAttribute("x1", x(i)); cross.setAttribute("x2", x(i)); cross.setAttribute("visibility", "visible");
    tip.textContent = `${points[i].time.slice(0, 16).replace("T", " ")}: ${v[i].toFixed(2)} ${unit}`;
  });
}

function drawWatch() {
  const query = $("search").value.trim().toUpperCase();
  const held = new Map(positionData.rows.map((r) => [r.symbol, r]));
  const names = [...new Set(["BTCUSDT", "ETHUSDT", ...held.keys()])].filter((s) => s.includes(query));
  if (query.length > 4 && query.endsWith("USDT") && !names.includes(query)) names.push(query);
  $("watch").innerHTML = names.map((s) => {
    const r = held.get(s);
    return `<button class="row ${s === window.selected ? "on" : ""}" data-symbol="${esc(s)}" data-side="${r?.side ?? "long"}">
      <b>${esc(s)}</b><span class="muted">${r ? r.side : "watch"}</span>
      <span class="${r ? tone(r.pnl) : "muted"}">${r ? money(r.pnl) : "–"}</span></button>`;
  }).join("") || "<p class='note'>Type a full contract name, such as SOLUSDT.</p>";
}

function drawPositions(p) {
  $("exposure").innerHTML = tile("Long", p.long.toFixed(2)) + tile("Short", p.short.toFixed(2)) +
    tile("Net exposure", money(p.long - p.short)) + tile("Open profit/loss", money(p.unrealised), tone(p.unrealised)) +
    tile("Fees paid", p.fees.toFixed(2));
  $("positions").innerHTML = table(["Contract", "Side", "Quantity", "Entry", "Price now", "Value", "Profit/loss", "%"],
    p.rows.map((r) => [cell(symbolButton(r.symbol, r.side)), cell(r.side), cell(price(r.quantity)), cell(price(r.entry)),
      cell(price(r.mark)), cell(r.value.toFixed(2)), cell(money(r.pnl), tone(r.pnl)), cell(`${money(r.pnl_pct * 100)}%`, tone(r.pnl))]));
}

async function load() {
  const mode = $("mode").value;
  try {
    const [s, eq, fills, pos, holdout] = await Promise.all([
      get(`/api/status?mode=${mode}`), get(`/api/equity?mode=${mode}`), get(`/api/fills?mode=${mode}&limit=500`),
      get(`/api/positions?mode=${mode}`), get("/api/holdout")]);
    positionData = pos;
    const change = s.equity ? (s.equity / s.start - 1) * 100 : 0, h = s.holdout;
    $("tiles").innerHTML =
      tile("Equity (USDT)", s.equity ? Number(s.equity).toFixed(2) : "–") +
      tile("Since start", `${money(change)}%`, tone(change)) +
      tile("Open profit/loss", money(pos.unrealised), tone(pos.unrealised)) +
      tile("Open positions", pos.rows.length) +
      tile("Gross exposure", (pos.long + pos.short).toFixed(2)) +
      tile("Fees paid", pos.fees.toFixed(2)) +
      tile("Unseen test", h ? (h.passed ? "✓ Passed" : "✗ Failed") : "Not run") +
      tile("Unseen Sharpe", h ? h.summary.sharpe.toFixed(2) : "–");
    $("state").textContent = s.halt ? "HALTED" : `${mode.toUpperCase()} ${mode === "live" ? "· REAL MONEY" : "· no real money"}`;
    $("banner").textContent = s.halt ? `⚠ Trading halted: ${s.halt}`
      : h && !h.passed ? "⚠ This strategy failed its test on unseen data. Paper trading only." : "";
    drawPositions(pos);
    drawWatch();
    // Open on the largest holding, so the first chart shows your own trade.
    const wanted = new URLSearchParams(location.search).get("symbol") ?? pos.rows[0]?.symbol;
    if (!opened && wanted) window.showSymbol?.(wanted, pos.rows.find((r) => r.symbol === wanted)?.side);
    opened = true;
    lineChart("equity-chart", eq, "equity", "USDT");
    lineChart("holdout-chart", holdout.points, "equity", "USDT");
    lineChart("drawdown-chart", holdout.points.map((p) => ({ time: p.time, dd: p.drawdown * 100 })), "dd", "%");
    $("fills").innerHTML = table(["Time (UTC)", "Contract", "Side", "Quantity", "Price", "Value"],
      fills.map((f) => [cell(f.time.slice(0, 16).replace("T", " ")), cell(symbolButton(f.symbol, f.quantity > 0 ? "long" : "short")),
        cell(f.quantity > 0 ? "BUY" : "SELL", f.quantity > 0 ? "up" : "down"), cell(Math.abs(f.quantity)), cell(price(f.price)),
        cell(Math.abs(f.quantity * f.price).toFixed(2))]));
    $("blockers").innerHTML = s.live_blockers.map((b) => `<li>${esc(b)}</li>`).join("") || "<li>Nothing: all conditions are met.</li>";
  } catch (err) {
    $("banner").textContent = `⚠ Could not load data: ${err.message}`;
  }
}

function showTab(name) {
  if (!$(`tab-${name}`)) return;
  for (const b of $("tabs").children) b.setAttribute("aria-selected", String(b.dataset.t === name));
  for (const s of document.querySelectorAll(".tab")) s.hidden = s.id !== `tab-${name}`;
}
$("tabs").addEventListener("click", (ev) => {
  const name = ev.target.dataset.t;
  if (name) history.replaceState(null, "", `#${name}`);
  showTab(name);
});
showTab(location.hash.slice(1));
$("theme").addEventListener("click", () => {
  const root = document.documentElement;
  root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
  window.redrawCandles?.();
});
$("search").addEventListener("input", drawWatch);
$("mode").addEventListener("change", load);
setInterval(() => { $("clock").textContent = `${new Date().toISOString().slice(0, 19).replace("T", " ")} UTC`; }, 1000);
load();
setInterval(load, 60000);
