// Decisions table and Time Machine. Helpers ($, esc, tile, get, money) come from app.js.
let filter = "ALL", decisionData = { rows: [] };
const pct = (v, d = 2) => (v === undefined ? "–" : `${v > 0 ? "+" : ""}${(v * 100).toFixed(d)}%`);

function drawDecisions() {
  const all = decisionData.rows;
  const count = (a) => all.filter((r) => r.action === a).length;
  $("actions").innerHTML = tile("Buying", count("BUY")) + tile("Selling", count("SELL")) + tile("Holding", count("HOLD")) + tile("Skipped: order too small", count("SKIP"));
  $("decision-time").textContent = decisionData.time
    ? `Last rebalance: ${decisionData.time.slice(0, 16).replace("T", " ")} UTC. Buy and sell show what was traded that day${decisionData.halted ? " (halted)" : ""}`
    : "No cycle yet. Run: python -m neptune run --mode paper";
  const shown = all.filter((r) => filter === "ALL" || r.action === filter).sort((a, b) => b.weight - a.weight);
  const widest = Math.max(1e-9, ...all.map((r) => Math.abs(r.weight)));
  $("decisions").innerHTML = shown.length
    ? "<tr><th>Contract</th><th>Action</th><th>Position</th><th>Short ◂ target size ▸ Long</th><th>Weight</th><th>Funding, 7d</th><th>Price change, 30d</th></tr>" +
      shown.map((r) => `<tr>
        <td>${symbolButton(r.symbol, r.position === "short" ? "short" : "long")}</td>
        <td><span class="badge ${r.action}">${r.action}</span></td><td>${r.position}</td>
        <td><div class="bar" title="${esc(r.symbol)}: ${pct(r.weight)}"><i class="${r.weight >= 0 ? "long" : "short"}" style="width:${(Math.abs(r.weight) / widest) * 50}%"></i></div></td>
        <td>${pct(r.weight)}</td><td>${pct(r.funding_7d, 3)}</td><td>${pct(r.momentum_30d, 1)}</td></tr>`).join("")
    : "<tr><td>Nothing in this group.</td></tr>";
}

async function loadDecisions() {
  try {
    decisionData = await get(`/api/decisions?mode=${$("mode").value}`);
    drawDecisions();
  } catch (err) {
    $("decision-time").textContent = `⚠ Could not load decisions: ${err.message}`;
  }
}

const scale = (lo, hi, a, b) => (v) => a + ((v - lo) / (hi - lo || 1)) * (b - a);

function fan(d) {
  const W = 900, H = 320, L = 64, R = 8, T = 8, B = 24, q = d.percentiles;
  const lo = Math.min(...q.p5), hi = Math.max(...q.p95);
  const x = scale(0, d.hours, L, W - R), y = scale(lo * 1.1, hi * 1.1, H - B, T);
  const line = (v) => v.map((p, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(p).toFixed(1)}`).join("");
  const band = (a, b) => `${line(q[a])}${q[b].map((p, i) => `L${x(i).toFixed(1)},${y(p).toFixed(1)}`).reverse().join("")}Z`;
  const grid = [lo, 0, hi].map((g) => `<line x1="${L}" x2="${W - R}" y1="${y(g)}" y2="${y(g)}" stroke="var(${g ? "--line" : "--muted"})"/>
    <text x="${L - 6}" y="${y(g) + 4}" text-anchor="end">${g ? money(g) : "0"}</text>`).join("");
  $("tm-fan").innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Range of profit and loss over time">
    <clipPath id="plot"><rect x="${L}" y="${T}" width="${W - L - R}" height="${H - T - B}"/></clipPath>${grid}
    <g clip-path="url(#plot)">
      <path d="${band("p5", "p95")}" fill="var(--series)" opacity=".15"/>
      <path d="${band("p25", "p75")}" fill="var(--series)" opacity=".25"/>
      ${d.samples.map((s) => `<path d="${line(s)}" fill="none" stroke="var(--muted)" stroke-width=".6" opacity=".35"/>`).join("")}
      <path d="${line(q.p50)}" fill="none" stroke="var(--series)" stroke-width="2"/>
      <line id="tm-cross" y1="${T}" y2="${H - B}" stroke="var(--ink)" visibility="hidden"/>
    </g>
    <text x="${L}" y="${H - 6}">now</text><text x="${W - R}" y="${H - 6}" text-anchor="end">${d.hours} hours</text></svg>
    <div class="note" id="tm-tip">Dark band: middle half of runs. Light band: 90% of runs. Thick line: middle run. Thin lines: 40 sample runs.</div>`;
  const svg = $("tm-fan").querySelector("svg");
  svg.addEventListener("pointermove", (ev) => {
    const r = svg.getBoundingClientRect();
    const h = Math.round(scale(L, W - R, 0, d.hours)(((ev.clientX - r.left) / r.width) * W));
    if (h < 0 || h > d.hours) return;
    $("tm-cross").setAttribute("x1", x(h));
    $("tm-cross").setAttribute("x2", x(h));
    $("tm-cross").setAttribute("visibility", "visible");
    $("tm-tip").textContent = `Hour ${h}: 5% of runs below ${money(q.p5[h])}, middle ${money(q.p50[h])}, 5% above ${money(q.p95[h])} USDT`;
  });
}

function histogram(d) {
  const W = 900, H = 200, B = 24, { edges, counts } = d.histogram;
  const x = scale(edges[0], edges[edges.length - 1], 8, W - 8), top = Math.max(...counts);
  $("tm-hist").innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Distribution of final profit and loss">
    ${counts.map((c, i) => {
      const h = (c / top) * (H - B - 8), mid = (edges[i] + edges[i + 1]) / 2;
      return `<rect x="${x(edges[i]) + 1}" y="${H - B - h}" width="${Math.max(1, x(edges[i + 1]) - x(edges[i]) - 2)}" height="${h}" rx="2" fill="var(${mid > 0 ? "--long" : "--short"})"><title>${money(edges[i])} to ${money(edges[i + 1])} USDT: ${c} runs</title></rect>`;
    }).join("")}
    <text x="8" y="${H - 6}">${money(edges[0])}</text><text x="${W - 8}" y="${H - 6}" text-anchor="end">${money(edges[edges.length - 1])}</text>
    <line x1="${x(0)}" x2="${x(0)}" y1="4" y2="${H - B}" stroke="var(--ink)"/>
    <text x="${x(0)}" y="${H - 6}" text-anchor="middle">0 (loss ◂ ▸ profit)</text></svg>`;
}

let tmRequest = 0;
async function runTimeMachine() {
  const mine = ++tmRequest;
  const symbol = $("tm-symbol").value.trim().toUpperCase();
  $("tm-tiles").innerHTML = tile("Running", "…");
  try {
    const d = await get(`/api/timemachine?symbol=${encodeURIComponent(symbol)}&side=${$("tm-side").value}&hours=${$("tm-hours").value}&stake=${encodeURIComponent($("tm-stake").value)}`);
    if (mine !== tmRequest) return; // a newer run replaced this one
    $("tm-result").textContent = `Results for ${symbol}, ${d.side}, ${d.hours} hours, ${d.stake} USDT`;
    $("tm-tiles").innerHTML =
      tile("Chance of profit", `${(d.chance_of_profit * 100).toFixed(1)}%`) + tile("Average result", money(d.average)) +
      tile("1 in 20 worse than", money(d.worst_5pct)) + tile("1 in 20 better than", money(d.best_5pct));
    fan(d);
    histogram(d);
  } catch (err) {
    if (mine !== tmRequest) return;
    $("tm-result").textContent = "";
    $("tm-tiles").innerHTML = tile("Could not run", "check the contract name");
    $("tm-fan").textContent = $("tm-hist").textContent = "";
  }
}

$("filters").addEventListener("click", (ev) => {
  if (!ev.target.dataset.f) return;
  filter = ev.target.dataset.f;
  for (const b of $("filters").children) b.setAttribute("aria-pressed", String(b.dataset.f === filter));
  drawDecisions();
});
// Any contract name on the page opens its chart and presets the Time Machine.
document.addEventListener("click", (ev) => {
  const target = ev.target.closest("[data-symbol]");
  if (!target) return;
  window.showSymbol(target.dataset.symbol, target.dataset.side);
  document.querySelector(".workspace").scrollIntoView({ behavior: "smooth" });
});
$("tm-form").addEventListener("submit", (ev) => { ev.preventDefault(); runTimeMachine(); });
$("mode").addEventListener("change", loadDecisions);
loadDecisions().then(runTimeMachine);
setInterval(loadDecisions, 60000);
