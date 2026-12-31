// Candlestick chart on canvas: price, volume, RSI, funding, your fills and entry.
(() => {
  const canvas = $("candles"), ctx = canvas.getContext("2d");
  const studies = { ema: true, rsi: true, funding: true };
  let data = null, interval = "1h", count = 140, offset = 0, hover = null, drag = null, request = 0;
  window.selected = "BTCUSDT";
  const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();

  const ema = (v, n) => v.reduce((out, x, i) => (out.push(i ? out[i - 1] + (2 / (n + 1)) * (x - out[i - 1]) : x), out), []);
  function rsi(v, n = 14) {
    let gain = 0, loss = 0;
    return v.map((x, i) => {
      if (!i) return null;
      const d = x - v[i - 1];
      gain += (Math.max(d, 0) - gain) / n;
      loss += (Math.max(-d, 0) - loss) / n;
      return i < n ? null : 100 - 100 / (1 + gain / (loss || 1e-12));
    });
  }

  function draw() {
    const dpr = window.devicePixelRatio || 1, W = canvas.clientWidth, H = canvas.clientHeight;
    canvas.width = W * dpr;
    canvas.height = H * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.font = "11px system-ui";
    if (!data?.candles.length) { ctx.fillStyle = css("--muted"); ctx.fillText("Loading…", 12, 20); return; }

    const all = data.candles, closes = all.map((c) => c[4]);
    const end = all.length - offset, start = Math.max(0, end - count), view = all.slice(start, end);
    const right = 72, width = W - right, step = width / view.length;
    const x = (i) => (i + 0.5) * step;
    const panes = [["price", 0.6], ["volume", 0.13], ...(studies.rsi ? [["rsi", 0.13]] : []), ...(studies.funding ? [["funding", 0.12]] : [])];
    const total = panes.reduce((s, p) => s + p[1], 0), box = {};
    let top = 0;
    for (const [name, share] of panes) { const h = ((H - 18) * share) / total; box[name] = { top: top + 4, h: h - 8 }; top += h; }

    const label = (text, y, color = css("--muted")) => { ctx.fillStyle = color; ctx.fillText(text, width + 6, y + 4); };
    const hline = (y, color, dash = []) => {
      ctx.strokeStyle = color; ctx.setLineDash(dash); ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(width, y); ctx.stroke(); ctx.setLineDash([]);
    };
    const polyline = (values, y, color) => {
      ctx.strokeStyle = color; ctx.lineWidth = 1.5; ctx.beginPath();
      let pen = false;
      values.forEach((v, i) => { if (v === null) return; pen ? ctx.lineTo(x(i), y(v)) : ctx.moveTo(x(i), y(v)); pen = true; });
      ctx.stroke(); ctx.lineWidth = 1;
    };

    // Price
    const entry = data.position?.entry;
    let lo = Math.min(...view.map((c) => c[3])), hi = Math.max(...view.map((c) => c[2]));
    if (entry && entry > lo * 0.7 && entry < hi * 1.3) { lo = Math.min(lo, entry); hi = Math.max(hi, entry); }
    const pad = (hi - lo) * 0.08 || hi * 0.01;
    const py = (v) => box.price.top + (1 - (v - lo + pad) / (hi - lo + 2 * pad)) * box.price.h;
    for (let k = 0; k <= 4; k++) { const v = lo + ((hi - lo) * k) / 4; hline(py(v), css("--line")); label(price(v), py(v)); }
    const body = Math.max(1, step * 0.7);
    view.forEach(([, o, h, l, c], i) => {
      const color = css(c >= o ? "--up" : "--down");
      ctx.strokeStyle = ctx.fillStyle = color;
      ctx.beginPath(); ctx.moveTo(x(i), py(h)); ctx.lineTo(x(i), py(l)); ctx.stroke();
      ctx.fillRect(x(i) - body / 2, py(Math.max(o, c)), body, Math.max(1, Math.abs(py(o) - py(c))));
    });
    if (studies.ema) {
      polyline(ema(closes, 20).slice(start, end), py, css("--series"));
      polyline(ema(closes, 50).slice(start, end), py, css("--amber"));
      ctx.fillStyle = css("--series"); ctx.fillText("EMA 20", 6, box.price.top + 10);
      ctx.fillStyle = css("--amber"); ctx.fillText("EMA 50", 56, box.price.top + 10);
    }
    const last = all[end - 1][4];
    hline(py(last), css("--muted"), [2, 3]);
    label(price(last), py(last), css("--ink"));
    if (entry) { hline(py(entry), css("--amber"), [6, 4]); ctx.fillStyle = css("--amber"); ctx.fillText(`entry ${price(entry)}`, width - 90, py(entry) - 4); }
    const span = all.length > 1 ? all[1][0] - all[0][0] : 3600000;
    for (const f of data.fills) {
      const i = view.findIndex((c) => Date.parse(f.time) >= c[0] && Date.parse(f.time) < c[0] + span);
      if (i < 0) continue;
      const buy = f.quantity > 0, y = py(buy ? view[i][3] : view[i][2]) + (buy ? 14 : -14), s = buy ? -1 : 1;
      ctx.fillStyle = css(buy ? "--long" : "--short");
      ctx.beginPath(); ctx.moveTo(x(i), y + s * 7); ctx.lineTo(x(i) - 6, y - s * 4); ctx.lineTo(x(i) + 6, y - s * 4); ctx.fill();
    }

    // Volume
    const vmax = Math.max(...view.map((c) => c[5]));
    view.forEach((c, i) => {
      const h = (c[5] / (vmax || 1)) * box.volume.h;
      ctx.fillStyle = css(c[4] >= c[1] ? "--up" : "--down"); ctx.globalAlpha = 0.55;
      ctx.fillRect(x(i) - body / 2, box.volume.top + box.volume.h - h, body, h); ctx.globalAlpha = 1;
    });
    ctx.fillStyle = css("--muted"); ctx.fillText("Volume (USDT)", 6, box.volume.top + 8);
    label(`${(vmax / 1e6).toFixed(1)}M`, box.volume.top + 6);

    if (studies.rsi) {
      const ry = (v) => box.rsi.top + (1 - v / 100) * box.rsi.h;
      for (const g of [30, 70]) { hline(ry(g), css("--line"), [4, 4]); label(g, ry(g)); }
      polyline(rsi(closes).slice(start, end), ry, css("--series"));
      ctx.fillStyle = css("--muted"); ctx.fillText("RSI 14", 6, box.rsi.top + 8);
    }
    if (studies.funding) {
      const shown = data.funding.filter(([t]) => t >= view[0][0] && t <= view[view.length - 1][0] + span);
      const max = Math.max(1e-6, ...shown.map((f) => Math.abs(f[1]))), mid = box.funding.top + box.funding.h / 2;
      hline(mid, css("--line"));
      for (const [t, rate] of shown) {
        const h = (rate / max) * (box.funding.h / 2);
        ctx.fillStyle = css(rate >= 0 ? "--long" : "--short");
        ctx.fillRect(((t - view[0][0]) / span + 0.5) * step - 1.5, mid - Math.max(h, 0), 3, Math.abs(h));
      }
      ctx.fillStyle = css("--muted"); ctx.fillText("Funding rate (above the line: longs pay)", 6, box.funding.top + 8);
      label(`${(max * 100).toFixed(3)}%`, box.funding.top + 6);
    }

    // Time axis and crosshair
    const stamp = (t) => new Date(t).toISOString().slice(interval === "1d" ? 0 : 5, interval === "1d" ? 10 : 16).replace("T", " ");
    ctx.fillStyle = css("--muted");
    const every = Math.ceil(110 / step);
    for (let i = 0; i < view.length; i += every) ctx.fillText(stamp(view[i][0]), Math.max(0, x(i) - 30), H - 4);
    const i = hover ? Math.min(view.length - 1, Math.floor(hover.x / step)) : view.length - 1;
    if (hover && hover.x < width) {
      ctx.strokeStyle = css("--muted"); ctx.setLineDash([3, 3]); ctx.beginPath();
      ctx.moveTo(x(i), 0); ctx.lineTo(x(i), H - 18); ctx.moveTo(0, hover.y); ctx.lineTo(width, hover.y); ctx.stroke(); ctx.setLineDash([]);
      if (hover.y >= box.price.top && hover.y <= box.price.top + box.price.h) {
        const v = lo - pad + (1 - (hover.y - box.price.top) / box.price.h) * (hi - lo + 2 * pad);
        ctx.fillStyle = css("--line"); ctx.fillRect(width, hover.y - 8, right, 16); label(price(v), hover.y, css("--ink"));
      }
    }
    const [t, o, h, l, c, v] = view[i];
    $("ohlc").innerHTML = `${stamp(t)} UTC &nbsp; O <b>${price(o)}</b> H <b>${price(h)}</b> L <b>${price(l)}</b> C <b class="${tone(c - o)}">${price(c)}</b>
      <span class="${tone(c - o)}">${money((c / o - 1) * 100)}%</span> &nbsp; Vol ${(v / 1e6).toFixed(2)}M`;
  }

  async function loadCandles() {
    const mine = ++request, symbol = window.selected;
    try {
      const next = await get(`/api/candles?symbol=${encodeURIComponent(symbol)}&interval=${interval}&mode=${$("mode").value}`);
      if (mine !== request) return; // a newer choice was made while this one loaded
      data = next;
      $("chart-title").textContent = symbol;
      $("chart-position").textContent = data.position
        ? `${data.position.quantity > 0 ? "Long" : "Short"} ${Math.abs(data.position.quantity)} at ${price(data.position.entry)}`
        : "No position";
      draw();
    } catch (err) {
      $("ohlc").textContent = `⚠ No chart for ${symbol}: ${err.message}`;
    }
  }

  window.redrawCandles = draw;
  window.showSymbol = (symbol, side) => {
    window.selected = symbol;
    offset = 0;
    $("tm-symbol").value = symbol;
    if (side) $("tm-side").value = side;
    drawWatch();
    loadCandles();
    window.runTimeMachine?.();
  };
  const pressed = (group, test) => { for (const b of $(group).children) b.setAttribute("aria-pressed", String(test(b.dataset))); };
  $("intervals").addEventListener("click", (ev) => {
    if (!ev.target.dataset.i) return;
    interval = ev.target.dataset.i;
    offset = 0;
    pressed("intervals", (d) => d.i === interval);
    loadCandles();
  });
  $("studies").addEventListener("click", (ev) => {
    const s = ev.target.dataset.s;
    if (!s) return;
    studies[s] = !studies[s];
    pressed("studies", (d) => studies[d.s]);
    draw();
  });
  const clamp = () => { if (data) offset = Math.max(0, Math.min(offset, data.candles.length - 20)); };
  canvas.addEventListener("wheel", (ev) => {
    ev.preventDefault();
    count = Math.round(Math.max(30, Math.min(500, count * (ev.deltaY > 0 ? 1.15 : 0.87))));
    clamp(); draw();
  }, { passive: false });
  canvas.addEventListener("pointerdown", (ev) => { drag = { x: ev.clientX, offset }; canvas.setPointerCapture(ev.pointerId); });
  canvas.addEventListener("pointerup", () => { drag = null; });
  canvas.addEventListener("pointerleave", () => { hover = null; draw(); });
  canvas.addEventListener("pointermove", (ev) => {
    const r = canvas.getBoundingClientRect();
    hover = { x: ev.clientX - r.left, y: ev.clientY - r.top };
    if (drag) { offset = drag.offset + Math.round(((ev.clientX - drag.x) / (r.width - 72)) * count); clamp(); }
    draw();
  });
  window.addEventListener("resize", draw);
  $("mode").addEventListener("change", loadCandles);
  loadCandles();
  setInterval(loadCandles, 30000);
})();
