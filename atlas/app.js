/* Knowledge Graph Research Atlas — static, dependency-free viewer for atlas/data/*.json.
 * Every figure on the page is read from the generated data; nothing is hard-coded,
 * so `make research` after adding new appendices refreshes the whole site. */
(function () {
  "use strict";

  const state = { atlas: null, table: null, tablePromise: null, docs: null, docsPromise: null, shownDoc: null };
  const main = document.getElementById("main");
  const footer = document.getElementById("footer");
  const RESEARCH_FOOTER = footer.innerHTML;
  const setFooter = (html) => { footer.innerHTML = html; };
  const tooltip = document.getElementById("tooltip");

  // ───────────────────────── helpers ─────────────────────────
  const esc = (v) => String(v == null ? "" : v).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const fmtInt = (n) => (n == null ? "—" : Number(n).toLocaleString("en-US"));
  const fmtPct = (x, d) => (x == null ? "—" : (x * 100).toFixed(d == null ? (x < 0.01 ? 2 : 1) : d) + "%");
  const fmtX = (x) => (x == null ? "—" : "×" + (x >= 10 ? Math.round(x) : x.toFixed(x >= 1 ? 1 : 2)));
  const safeUrl = (u) => (/^https?:\/\//i.test(u || "") ? u : "#");
  const capById = () => Object.fromEntries(state.atlas.capabilities.map((c) => [c.id, c]));
  const layerById = () => Object.fromEntries(state.atlas.layers.map((l) => [l.id, l]));
  const ins = () => state.atlas.insights;
  const facetName = (facet, id) => ((state.atlas.facets[facet] || []).find((v) => v.id === id) || { name: id }).name;
  const KIND_LABEL = { paper: "Paper", repository: "Repository", post: "Post", article: "Article", discussion: "Discussion", video: "Video", report: "Report", reference: "Reference", model: "Model", dataset: "Dataset", demo: "Demo", patent: "Patent" };
  // The icons the Markdown copies use too: atlas.json carries them from src/knowledge_graphs/research/icons.py,
  // so this file holds none of its own. Beside a word they are decoration, hidden from screen readers.
  const I = () => state.atlas.icons;
  const ico = (icon) => (icon ? `<span class="ico" aria-hidden="true">${icon}</span>` : "");
  const kindLabel = (k) => [I().kind[k], KIND_LABEL[k] || k].filter(Boolean).join(" ");

  function metricText(s) {
    if (s.citations) return fmtInt(s.citations) + " citations";
    if (s.stars) return fmtInt(s.stars) + " stars";
    if (s.points) return fmtInt(s.points) + " points";
    if (s.downloads) return fmtInt(s.downloads) + " downloads/mo";
    if (s.likes) return fmtInt(s.likes) + " likes";
    return "";
  }

  function sourceItem(id) {
    const s = state.atlas.sources[id];
    if (!s) return "";
    const meta = [kindLabel(s.kind), s.byline, s.year, metricText(s)].filter(Boolean).map(esc).join(" · ");
    return `<li><div class="t"><a href="${esc(safeUrl(s.url))}" target="_blank" rel="noopener noreferrer">${esc(s.title)}</a></div>
      <div class="m">${meta}</div>${s.description ? `<div class="d">${esc(s.description)}</div>` : ""}</li>`;
  }

  function trendBadge(t) {
    if (t == null) return "";
    const up = t >= 1.15, down = t <= 0.87;
    const cls = up ? "trend-up arrow-up" : down ? "trend-down arrow-down" : "muted";
    return `<span class="${cls}" title="Share of papers in 2025–27 relative to 2019–22">${fmtX(t)}</span>`;
  }

  const statusPill = (s) => `<span class="pill ${esc(s)}">${ico(I().status[s])}${esc(s)}</span>`;

  // A tooltip's HTML is built here, from escaped values, and kept in this list; the element that shows it
  // holds only its index, so nothing read back from the page is ever parsed as HTML. route() empties it.
  const tips = [];
  const tipAttr = (html) => `data-tip="${tips.push(html) - 1}"`;

  function showTip(evt, html) {
    tooltip.innerHTML = html;
    tooltip.hidden = false;
    const pad = 14, w = tooltip.offsetWidth, h = tooltip.offsetHeight;
    let x = evt.clientX + pad, y = evt.clientY + pad;
    if (x + w > window.innerWidth - 8) x = evt.clientX - w - pad;
    if (y + h > window.innerHeight - 8) y = evt.clientY - h - pad;
    tooltip.style.left = x + "px";
    tooltip.style.top = y + "px";
  }
  const hideTip = () => { tooltip.hidden = true; };

  function bindTips(root) {
    root.querySelectorAll("[data-tip]").forEach((el) => {
      const html = tips[Number(el.dataset.tip)];
      if (html === undefined) return;
      el.addEventListener("mousemove", (e) => showTip(e, html));
      el.addEventListener("mouseleave", hideTip);
      el.addEventListener("focus", (e) => { const r = el.getBoundingClientRect(); showTip({ clientX: r.right, clientY: r.top }, html); });
      el.addEventListener("blur", hideTip);
    });
    root.querySelectorAll("[data-table-toggle]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const t = document.getElementById(btn.getAttribute("data-table-toggle"));
        const open = t.hidden;
        t.hidden = !open;
        btn.textContent = `${I().heading.table} ${open ? "Hide table" : "Show as table"}`;
        btn.setAttribute("aria-expanded", String(open));
      });
    });
  }

  // Round tick steps (1, 2, 2.5, 5 × 10^k) so axis labels land on clean values.
  function niceTicks(v, n) {
    const raw = Math.max(v, 1e-9) / (n || 4);
    const p = Math.pow(10, Math.floor(Math.log10(raw)));
    const m = raw / p;
    const step = (m <= 1 ? 1 : m <= 2 ? 2 : m <= 2.5 ? 2.5 : m <= 5 ? 5 : 10) * p;
    const top = Math.ceil(v / step - 1e-9) * step;
    const ticks = [];
    for (let t = 0; t <= top + step / 2; t += step) ticks.push(+t.toPrecision(12));
    return { max: top, ticks };
  }

  function tableHtml(id, headers, rows) {
    return `<button class="table-toggle" data-table-toggle="${id}" aria-expanded="false" aria-controls="${id}">${I().heading.table} Show as table</button>
      <table class="data" id="${id}" hidden><thead><tr>${headers.map((h, i) => `<th class="${i ? "num" : ""}">${esc(h)}</th>`).join("")}</tr></thead>
      <tbody>${rows.map((r) => `<tr>${r.map((c, i) => `<td class="${i ? "num" : ""}">${esc(c)}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
  }

  // ───────────────────────── charts (SVG) ─────────────────────────
  // Vertical bars, one series: magnitude over time.
  function barChart({ data, width = 760, height = 230, color = "var(--series-1)", tip, yFormat = fmtInt }) {
    const m = { t: 10, r: 8, b: 26, l: 44 };
    const iw = width - m.l - m.r, ih = height - m.t - m.b;
    const { max, ticks } = niceTicks(Math.max(...data.map((d) => d.v)));
    const bw = iw / data.length;
    let s = `<svg class="chart" viewBox="0 0 ${width} ${height}" role="img" aria-label="Bar chart">`;
    s += `<g class="grid">${ticks.map((t) => { const y = m.t + ih - (t / max) * ih; return `<line x1="${m.l}" x2="${width - m.r}" y1="${y}" y2="${y}"/><text x="${m.l - 6}" y="${y + 3}" text-anchor="end">${esc(yFormat(t))}</text>`; }).join("")}</g>`;
    data.forEach((d, i) => {
      const h = Math.max((d.v / max) * ih, d.v > 0 ? 1 : 0);
      const x = m.l + i * bw + Math.max(1, bw * 0.12);
      const w = Math.max(1, bw - Math.max(2, bw * 0.24));
      const y = m.t + ih - h;
      const r = Math.min(4, w / 2, h);
      s += `<path class="bar" d="M${x},${m.t + ih} V${y + r} Q${x},${y} ${x + r},${y} H${x + w - r} Q${x + w},${y} ${x + w},${y + r} V${m.t + ih} Z" fill="${color}"/>`;
      s += `<rect class="hit" x="${m.l + i * bw}" y="${m.t}" width="${bw}" height="${ih}" ${tipAttr(tip(d))} tabindex="-1"/>`;
      const every = data.length > 24 ? 4 : data.length > 12 ? 2 : 1;
      if (i % every === 0 || i === data.length - 1) s += `<text x="${m.l + i * bw + bw / 2}" y="${height - 8}" text-anchor="middle">${esc(d.k)}</text>`;
    });
    s += `<line x1="${m.l}" x2="${width - m.r}" y1="${m.t + ih}" y2="${m.t + ih}" stroke="var(--border)"/></svg>`;
    return s;
  }

  // Multi-line (≤4 series), shares over time, direct labels at line ends.
  function lineChart({ series, width = 760, height = 260, yFormat = (v) => fmtPct(v, v && v < 0.1 && Math.round(v * 1000) % 10 ? 1 : 0) }) {
    const m = { t: 12, r: 120, b: 26, l: 44 };
    const iw = width - m.l - m.r, ih = height - m.t - m.b;
    const xs = [...new Set(series.flatMap((s) => s.points.map((p) => p.x)))].sort((a, b) => a - b);
    const { max, ticks } = niceTicks(Math.max(...series.flatMap((s) => s.points.map((p) => p.y))));
    const X = (x) => m.l + ((x - xs[0]) / Math.max(1, xs[xs.length - 1] - xs[0])) * iw;
    const Y = (y) => m.t + ih - (y / max) * ih;
    let s = `<svg class="chart" viewBox="0 0 ${width} ${height}" role="img" aria-label="Line chart">`;
    s += `<g class="grid">${ticks.map((t) => `<line x1="${m.l}" x2="${m.l + iw}" y1="${Y(t)}" y2="${Y(t)}"/><text x="${m.l - 6}" y="${Y(t) + 3}" text-anchor="end">${esc(yFormat(t))}</text>`).join("")}</g>`;
    xs.forEach((x, i) => { if (i % 2 === 0 || i === xs.length - 1) s += `<text x="${X(x)}" y="${height - 8}" text-anchor="middle">${x}</text>`; });
    // place end labels without collisions
    const ends = series.map((se) => ({ se, y: Y(se.points[se.points.length - 1].y) })).sort((a, b) => a.y - b.y);
    for (let i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 13) ends[i].y = ends[i - 1].y + 13;
    series.forEach((se) => {
      const d = se.points.map((p, i) => `${i ? "L" : "M"}${X(p.x).toFixed(1)},${Y(p.y).toFixed(1)}`).join(" ");
      s += `<path d="${d}" fill="none" stroke="${se.color}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>`;
      const last = se.points[se.points.length - 1];
      s += `<circle cx="${X(last.x)}" cy="${Y(last.y)}" r="4" fill="${se.color}" stroke="var(--surface-1)" stroke-width="2"/>`;
    });
    ends.forEach(({ se, y }) => { s += `<text x="${m.l + iw + 10}" y="${y + 4}" class="label-strong">${esc(se.name)} ${esc(yFormat(se.points[se.points.length - 1].y))}</text>`; });
    // crosshair hit zones
    const step = iw / Math.max(1, xs.length - 1);
    xs.forEach((x) => {
      const rows = series.map((se) => { const p = se.points.find((q) => q.x === x); return p ? `<div><i style="display:inline-block;width:10px;height:3px;background:${se.color};margin-right:6px;vertical-align:middle"></i>${esc(se.name)}: <b>${esc(yFormat(p.y))}</b></div>` : ""; }).join("");
      s += `<rect class="hit" x="${X(x) - step / 2}" y="${m.t}" width="${step}" height="${ih}" ${tipAttr(`<div><b>${esc(x)}</b></div>${rows}`)}/>`;
    });
    s += `<line x1="${m.l}" x2="${m.l + iw}" y1="${m.t + ih}" y2="${m.t + ih}" stroke="var(--border)"/></svg>`;
    return s;
  }

  // Width of a chart label in SVG units (11px chart font), measured once per string.
  const measureCtx = document.createElement("canvas").getContext("2d");
  function textWidth(str, weight = 600) {
    measureCtx.font = `${weight} 11px ${getComputedStyle(document.body).fontFamily}`;
    return measureCtx.measureText(str).width;
  }

  // Horizontal diverging bars on a log2 scale around 1× (polarity: up vs down). The scale runs from
  // the smallest ratio to the largest (at least ×0.5 to ×2), so the ×1 line sits where the data puts
  // it and neither side is drawn empty; ×2 and ×0.5 still get bars of the same length. Beyond ×128
  // either way a bar stops at the edge and its label gives the value. As in charts.py.
  function divergingBars({ rows, width = 760, rowH = 20, posLabel, negLabel, posColor = "var(--div-pos)", negColor = "var(--div-neg)", link = true }) {
    // Left margin fits the longest name, so labels never run off the left edge.
    const m = { t: 22, r: 60, b: 8, l: Math.min(330, Math.ceil(Math.max(120, ...rows.map((r) => textWidth(r.name))) + 16)) };
    const iw = width - m.l - m.r;
    const height = m.t + rows.length * rowH + m.b;
    const room = 44; // left of the longest shrinking bar, for its label
    const log = (v) => Math.max(-7, Math.min(7, Math.log2(Math.max(v, 1e-3))));
    const lo = Math.min(-1, ...rows.map((r) => log(r.v))), hi = Math.max(1, ...rows.map((r) => log(r.v)));
    const X = (v) => m.l + room + ((log(v) - lo) / (hi - lo)) * (iw - room);
    const mid = X(1);
    let s = `<svg class="chart" viewBox="0 0 ${width} ${height}" role="img" aria-label="Diverging bar chart">`;
    s += `<text x="${mid - 8}" y="12" text-anchor="end">◀ ${esc(negLabel)}</text><text x="${mid + 8}" y="12">${esc(posLabel)} ▶</text>`;
    rows.forEach((r, i) => {
      const y = m.t + i * rowH;
      const x0 = Math.min(mid, X(r.v)), x1 = Math.max(mid, X(r.v));
      const w = Math.max(1.5, x1 - x0);
      const color = r.v >= 1 ? posColor : negColor;
      const label = link ? `<a href="#/c/${esc(r.id)}"><text x="${m.l - 8}" y="${y + rowH / 2 + 4}" text-anchor="end" class="label-strong">${esc(r.name)}</text></a>` : `<text x="${m.l - 8}" y="${y + rowH / 2 + 4}" text-anchor="end" class="label-strong">${esc(r.name)}</text>`;
      s += label;
      const bh = rowH - 7, by = y + 3.5;
      const rr = Math.min(4, w / 2);
      const d = r.v >= 1
        ? `M${x0},${by} H${x0 + w - rr} Q${x0 + w},${by} ${x0 + w},${by + rr} V${by + bh - rr} Q${x0 + w},${by + bh} ${x0 + w - rr},${by + bh} H${x0} Z`
        : `M${x1},${by} H${x1 - w + rr} Q${x1 - w},${by} ${x1 - w},${by + rr} V${by + bh - rr} Q${x1 - w},${by + bh} ${x1 - w + rr},${by + bh} H${x1} Z`;
      s += `<path class="bar" d="${d}" fill="${color}"/>`;
      s += `<text x="${r.v >= 1 ? x1 + 6 : x0 - 6}" y="${y + rowH / 2 + 4}" text-anchor="${r.v >= 1 ? "start" : "end"}">${esc(fmtX(r.v))}</text>`;
      s += `<rect class="hit" x="${m.l}" y="${y}" width="${iw}" height="${rowH}" ${tipAttr(r.tip)}/>`;
    });
    s += `<line x1="${mid}" x2="${mid}" y1="${m.t - 4}" y2="${height - m.b}" stroke="var(--text-tertiary)" stroke-dasharray="2 3"/></svg>`;
    return s;
  }

  function hbars(items, max) {
    const mx = max || Math.max(1, ...items.map((i) => i.v));
    return `<div class="hbars">${items.map((i) => `<div class="hbar"><div>${i.href ? `<a href="${esc(i.href)}">${esc(i.k)}</a>` : esc(i.k)}</div><div class="track"><div class="fill" style="width:${(100 * i.v) / mx}%"></div></div><div class="v">${fmtInt(i.v)}</div></div>`).join("")}</div>`;
  }

  // ───────────────────────── views ─────────────────────────
  function resolvePath(path) {
    let v = ins();
    for (const k of path) { if (v == null) return null; v = v[String(k)]; }
    return v;
  }
  function fmtEvidence(v, f) { return f === "pct" ? fmtPct(v) : f === "x" ? fmtX(v) : fmtInt(v); }

  function viewOverview() {
    const a = state.atlas, t = ins().totals, g = t.by_group;
    const ppy = Object.entries(ins().papers_per_year).map(([k, v]) => ({ k: Number(k), v })).filter((d) => d.k >= 2000 && d.k <= 2026);
    const mapped = (t.classified_text + t.classified_topic) / t.sources;

    const paradigms = ins().paradigms_by_year;
    const pick = [["llm", "LLMs", "var(--series-1)"], ["embedding", "Embeddings", "var(--series-2)"], ["symbolic", "Symbolic", "var(--series-3)"], ["agentic", "Agentic", "var(--series-4)"]];
    const series = pick.map(([id, name, color]) => ({ name, color, points: Object.entries(paradigms[id] || {}).map(([x, y]) => ({ x: Number(x), y })).filter((p) => p.x >= 2014 && p.x <= 2026) }));
    const years = series[0].points.map((p) => p.x);

    const caps = a.capabilities.map((c) => ({ c, e: ins().capabilities[c.id] }));
    const momentum = caps.filter((x) => x.e.by_group.research >= 40).sort((p, q) => q.e.trend - p.e.trend);
    const momentumRows = momentum.map(({ c, e }) => ({ id: c.id, name: c.name, v: e.trend, tip: `<b>${esc(c.name)}</b><br>Share of papers 2019–22: <b>${fmtPct(e.share_by_period["2019–2022"])}</b><br>Share 2025–27: <b>${fmtPct(e.share_by_period["2025–2027"])}</b><br>Momentum: <b>${fmtX(e.trend)}</b>` }));
    const practice = caps.filter((x) => x.e.total >= 100).sort((p, q) => q.e.practice_index - p.e.practice_index);
    const practiceRows = practice.map(({ c, e }) => ({ id: c.id, name: c.name, v: e.practice_index, tip: `<b>${esc(c.name)}</b><br>Papers: <b>${fmtInt(e.by_group.research || 0)}</b><br>Repos + posts/articles: <b>${fmtInt((e.by_group.code || 0) + (e.by_group.practice || 0))}</b><br>Practice ÷ research share: <b>${fmtX(e.practice_index)}</b>` }));

    const charts = {
      "llm-shift": `<div class="card chart-card"><div class="chart-title">Share of each year's KG papers using each paradigm</div><div class="chart-sub">Papers can use several paradigms; years with ≥30 papers. Hover for values.</div>
        ${lineChart({ series })}${tableHtml("tbl-paradigm", ["Year", ...pick.map((p) => p[1])], years.map((y) => [y, ...series.map((se) => fmtPct((se.points.find((p) => p.x === y) || {}).y || 0))]))}</div>`,
      "graphrag-breakout": `<div class="card chart-card"><div class="chart-title">Momentum: share of papers in 2025–27 vs 2019–22</div><div class="chart-sub">Log scale around ×1 (unchanged share). Capabilities with at least 40 papers. Click a name to open it.</div>
        ${divergingBars({ rows: momentumRows, posLabel: "growing share", negLabel: "shrinking share" })}${tableHtml("tbl-momentum", ["Capability", "2019–22", "2025–27", "Momentum"], momentum.map(({ c, e }) => [c.name, fmtPct(e.share_by_period["2019–2022"]), fmtPct(e.share_by_period["2025–2027"]), fmtX(e.trend)]))}</div>`,
      "practice-gap": `<div class="card chart-card"><div class="chart-title">Where practice and research diverge</div><div class="chart-sub">Share of repositories + practitioner posts divided by share of papers (log scale). Capabilities with ≥100 sources.</div>
        ${divergingBars({ rows: practiceRows, posLabel: "practice-heavy", negLabel: "research-heavy", posColor: "var(--series-2)", negColor: "var(--series-1)" })}${tableHtml("tbl-practice", ["Capability", "Papers", "Repos + practice", "Index"], practice.map(({ c, e }) => [c.name, fmtInt(e.by_group.research || 0), fmtInt((e.by_group.code || 0) + (e.by_group.practice || 0)), fmtX(e.practice_index)]))}</div>`,
    };

    const conclusions = (a.conclusions.conclusions || []).map((c, i) => `
      <article class="card conclusion" id="finding-${esc(c.id)}">
        <div class="num">${ico(I().heading.finding)}Finding ${i + 1}</div>
        <h3>${esc(c.title)}</h3>
        <p>${esc(c.claim)}</p>
        <div class="evidence">${c.evidence.map((ev) => `<div class="chip-stat"><b>${esc(fmtEvidence(resolvePath(ev.path), ev.format))}</b><span>${esc(ev.label)}</span></div>`).join("")}</div>
        ${charts[c.id] || ""}
        <div class="implication"><strong>${ico(I().heading.decision)}What this repo does about it</strong>${esc(c.implication)}</div>
        ${c.sources && c.sources.length ? `<details class="flagships"><summary>${ico(I().figure.sources)}Flagship sources (${c.sources.length})</summary><ul class="source-list">${c.sources.map(sourceItem).join("")}</ul></details>` : ""}
      </article>`).join("");

    main.innerHTML = `
      <section class="hero">
        <div class="eyebrow">Knowledge graph research, synthesised</div>
        <h1>${ico(I().view.Findings)}What ${fmtInt(t.sources)} sources say about knowledge graphs</h1>
        <p class="lede">Every paper, repository, post, model, dataset and patent in the five research appendices — parsed, de-duplicated and classified onto one taxonomy of ${a.capabilities.length} capabilities and ${a.capabilities.reduce((n, c) => n + c.techniques.length, 0)} techniques. The findings below are computed from that catalog and refresh whenever new research is added.</p>
      </section>
      <div class="stats">
        <div class="stat"><div class="value">${fmtInt(t.by_kind.paper)}</div><div class="label">${ico(I().figure.papers)}papers (1983–2027)</div></div>
        <div class="stat"><div class="value">${fmtInt(t.by_kind.repository)}</div><div class="label">${ico(I().figure.repositories)}GitHub repositories</div></div>
        <div class="stat"><div class="value">${fmtInt(g.practice)}</div><div class="label">${ico(I().figure.practice)}posts, articles, threads &amp; videos</div></div>
        <div class="stat"><div class="value">${fmtInt(g.artefact)}</div><div class="label">${ico(I().figure.artefacts)}models &amp; datasets</div></div>
        <div class="stat"><div class="value">${fmtInt(t.by_kind.patent)}</div><div class="label">${ico(I().figure.patents)}patents</div></div>
        <div class="stat"><div class="value">${fmtPct(mapped, 0)}</div><div class="label">${ico(I().figure.mapped)}mapped to a capability</div></div>
      </div>
      <div class="card chart-card">
        <div class="chart-title">Knowledge-graph papers per year</div>
        <div class="chart-sub">Dated papers in appendices A1 and A2, 2000–2026 (2027 is partial). Hover a bar for its count.</div>
        ${barChart({ data: ppy, tip: (d) => `<b>${esc(d.k)}</b><br>${fmtInt(d.v)} papers` })}
        ${tableHtml("tbl-ppy", ["Year", "Papers"], ppy.map((d) => [d.k, fmtInt(d.v)]))}
      </div>
      <h2>${ico(I().heading.findings)}Findings</h2>
      <p class="section-intro">Each finding states a claim, the live figures behind it, and the design decision it drives in this repository.</p>
      ${conclusions}
      <h2 id="measured">${ico(I().heading.measured)}Measured on this machine</h2>
      <p class="section-intro">The findings above come from the research. These come from benchmarks run here by <code>make bench</code>, each decided by a rule written before it ran; one is never presented as the other. <a href="#/plan/benchmarks">The benchmark plan</a> explains how.</p>
      <div id="measured-list"><p class="muted">Loading the benchmark results…</p></div>`;
    loadDocs().then((d) => { const box = document.getElementById("measured-list"); if (box) box.innerHTML = measuredCards(d.measured); });
    bindTips(main);
  }

  function viewLandscape() {
    const a = state.atlas;
    const maxEv = Math.max(...a.capabilities.map((c) => ins().capabilities[c.id].total));
    const primer = (a.concepts || []).map((c) => `<div class="card"><dl><dt><a href="#/c/${esc(c.capability)}">${esc(c.term)}</a></dt><dd>${esc(c.definition)}</dd></dl></div>`).join("");
    const layers = a.layers.map((l, i) => {
      const members = a.capabilities.filter((c) => c.layer === l.id);
      return `<section class="layer" id="layer-${esc(l.id)}">
        <div class="layer-head"><div class="idx">${i + 1}</div><h3>${ico(I().layer[l.id])}${esc(l.name)}</h3><div class="q">${esc(l.question)}</div><p class="small muted">${esc(l.summary)}</p></div>
        <div class="tiles">${members.map((c) => { const e = ins().capabilities[c.id]; return `<a class="tile" href="#/c/${esc(c.id)}">
            <div class="name">${esc(c.name)}</div>
            <div class="meter" aria-hidden="true"><span style="width:${Math.max(2, (100 * Math.sqrt(e.total)) / Math.sqrt(maxEv))}%"></span></div>
            <div class="meta"><span>${fmtInt(e.total)} sources</span>${trendBadge(e.trend)}${statusPill(c.status.status)}</div></a>`; }).join("")}</div>
      </section>`;
    }).join("");
    main.innerHTML = `
      <section class="hero"><div class="eyebrow">Concepts &amp; techniques</div><h1>${ico(I().view["Concepts & techniques"])}The knowledge-graph landscape</h1>
        <p class="lede">Everything in the research fits into nine layers — from how knowledge is shaped to how organisations govern it. Each tile is one <b>capability</b>: a single interface this repository implements once, with every technique from the research as a variant behind it. Bar length is evidence (square-root scale); the arrow is momentum in recent papers.</p></section>
      <h2>${ico(I().heading.core_ideas)}Start here: the core ideas</h2>
      <div class="primer">${primer}</div>
      <div id="concept-pages" style="margin-top:14px"></div>
      <h2>${ico(I().heading.layers)}Nine layers, ${a.capabilities.length} capabilities</h2>
      ${layers}`;
    bindTips(main);
    loadDocs().then((d) => { const box = document.getElementById("concept-pages"); if (box) box.innerHTML = menuTiles(d.menus, "concepts"); });
  }

  function viewCapability(id) {
    const a = state.atlas, caps = capById(), layers = layerById();
    const c = caps[id];
    if (!c) { main.innerHTML = `<p>Unknown capability <code>${esc(id)}</code>. <a href="#/landscape">Back to the landscape</a>.</p>`; return; }
    const e = ins().capabilities[id];
    const ppy = ins().papers_per_year;
    const share = Object.entries(e.papers_by_year).map(([y, n]) => ({ x: Number(y), y: n / (ppy[y] || 1) })).filter((p) => p.x >= 2012 && p.x <= 2026 && ppy[p.x] >= 30);
    const techMax = Math.max(1, ...Object.values(e.techniques));
    const techItems = c.techniques.map((t) => ({ k: t.name, v: e.techniques[t.id] || 0, done: c.status.techniques_done.includes(t.id) }));
    const dependents = a.capabilities.filter((x) => (x.depends_on || []).includes(id));
    const F = I().figure, H = I().heading;
    const tabs = [
      ["papers", F.papers, "Most-cited papers"], ["repositories", F.stars, "Most-starred repos"], ["practice", F.practice, "Practitioner"],
      ["artefacts", F.artefacts, "Models & datasets"], ["recent_papers", F.newest, "Newest papers"], ["surveys", F.surveys, "Surveys"],
      ["tutorials", F.tutorials, "Tutorials"], ["patents", F.patents, "Patents"],
    ].filter(([k]) => (e.top[k] || []).length);
    const g = e.by_group;
    main.innerHTML = `
      <div class="crumbs"><a href="#/landscape">Landscape</a> › <a href="#/landscape" data-layer="${esc(c.layer)}">${ico(I().layer[c.layer])}${esc(layers[c.layer].name)}</a></div>
      <div class="cap-head"><div><h1>${ico(I().layer[c.layer])}${esc(c.name)}</h1><p class="lede">${esc(c.summary)}</p></div><div>${statusPill(c.status.status)}</div></div>
      <div class="stats">
        <div class="stat"><div class="value">${fmtInt(e.total)}</div><div class="label">${ico(F.sources)}sources</div></div>
        <div class="stat"><div class="value">${fmtInt(g.research || 0)}</div><div class="label">${ico(F.papers)}papers</div></div>
        <div class="stat"><div class="value">${fmtInt(g.code || 0)}</div><div class="label">${ico(F.repositories)}repositories &amp; demos</div></div>
        <div class="stat"><div class="value">${fmtInt(g.practice || 0)}</div><div class="label">${ico(F.practice)}practitioner sources</div></div>
        <div class="stat"><div class="value">${trendBadge(e.trend)}</div><div class="label">${ico(F.momentum)}momentum (2025–27 vs 2019–22)</div></div>
        <div class="stat"><div class="value">${fmtX(e.practice_index)}</div><div class="label">${ico(F.practice_index)}practice ÷ research share</div></div>
      </div>
      <div class="explain">
        <div class="card"><h3>${ico(H.why)}Why it matters</h3><p>${esc(c.why)}</p></div>
        <div class="card"><h3>${ico(H.how)}How it works</h3><p>${esc(c.how)}</p></div>
      </div>
      <h2>${ico(H.techniques)}Techniques in the research</h2>
      <p class="section-intro">Each technique is one variant behind this capability's port — implemented once. Counts are sources mentioning it.</p>
      <div class="card"><div class="hbars">${techItems.map((t) => `<div class="hbar"><div>${esc(t.k)} ${t.done ? `<span class="pill implemented">${ico(I().status.done)}done</span>` : ""}</div><div class="track"><div class="fill" style="width:${(100 * t.v) / techMax}%"></div></div><div class="v">${fmtInt(t.v)}</div></div>`).join("")}</div></div>
      <h2>${ico(H.over_time)}Over time and where it is applied</h2>
      <div class="grid grid-2">
        <div class="card chart-card"><div class="chart-title">Share of each year's KG papers</div><div class="chart-sub">Years with ≥30 papers.</div>
          ${share.length > 1 ? lineChart({ series: [{ name: "Share", color: "var(--series-1)", points: share }], height: 200, yFormat: (v) => fmtPct(v, 1) }) : '<p class="muted">Too few dated papers to chart.</p>'}
          ${tableHtml("tbl-cap-share", ["Year", "Papers", "Share"], share.map((p) => [p.x, fmtInt(e.papers_by_year[p.x]), fmtPct(p.y)]))}</div>
        <div class="card"><div class="chart-title">Where it is applied</div><div class="chart-sub">Domains of the sources (a source can have several).</div>
          ${Object.keys(e.domains).length ? hbars(Object.entries(e.domains).map(([k, v]) => ({ k: facetName("domains", k), v }))) : '<p class="muted">No domain-specific sources.</p>'}</div>
      </div>
      <h2>${ico(H.implements)}How this repo implements and tests it</h2>
      <div class="card"><dl class="impl">
        <dt>Port</dt><dd><code class="port">${esc(c.port)}</code></dd>
        <dt>Implementation</dt><dd>${esc(c.implement)}</dd>
        <dt>Test contract</dt><dd>${esc(c.test)}</dd>
        <dt>Pitfalls</dt><dd>${esc(c.pitfalls)}</dd>
        <dt>Builds on</dt><dd>${(c.depends_on || []).length ? c.depends_on.map((d) => `<a class="tag" href="#/c/${esc(d)}">${esc(caps[d].name)}</a>`).join("") : '<span class="muted">Nothing — a foundation capability.</span>'}</dd>
        <dt>Used by</dt><dd>${dependents.length ? dependents.map((d) => `<a class="tag" href="#/c/${esc(d.id)}">${esc(d.name)}</a>`).join("") : '<span class="muted">No other capability depends on it yet.</span>'}</dd>
        <dt>Often studied with</dt><dd>${Object.entries(e.co_capabilities).map(([k, v]) => `<a class="tag" href="#/c/${esc(k)}" title="${fmtInt(v)} shared sources">${esc(caps[k].name)}</a>`).join("") || "—"}</dd>
        <dt>Registered variants</dt><dd>${c.status.variants.length ? c.status.variants.map((v) => `<code>${esc(v.technique)}</code> → <code>${esc(v.module)}.${esc(v.name)}</code> (${esc(v.backend)})`).join("<br>") : '<span class="muted">None yet — status <b>planned</b>. See the <a href="#/plan">build plan</a>.</span>'}</dd>
      </dl></div>
      <h2>${ico(H.key_sources)}Key sources</h2>
      <div class="tabs" role="tablist">${tabs.map(([k, icon, label], i) => `<button role="tab" aria-selected="${i === 0}" data-tab="${k}">${ico(icon)}${esc(label)}</button>`).join("")}</div>
      <ul class="source-list" id="tab-panel" role="tabpanel"></ul>
      <p><a class="btn" href="#/sources?cap=${esc(id)}">Explore all ${fmtInt(e.total)} sources →</a></p>`;
    const panel = document.getElementById("tab-panel");
    const show = (k) => { panel.innerHTML = (e.top[k] || []).map(sourceItem).join(""); main.querySelectorAll("[data-tab]").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.tab === k))); };
    main.querySelectorAll("[data-tab]").forEach((b) => b.addEventListener("click", () => show(b.dataset.tab)));
    if (tabs.length) show(tabs[0][0]);
    bindTips(main);
  }

  function viewPlan() {
    const a = state.atlas, caps = capById(), layers = layerById();
    const backlog = a.backlog;
    const ready = backlog.filter((r) => r.ready).sort((p, q) => q.priority_score - p.priority_score);
    const intake = a.intake;
    main.innerHTML = `
      <section class="hero"><div class="eyebrow">Plan</div><h1>${ico(I().view.Plan)}How every source becomes implementation — once</h1>
        <p class="lede">The research describes thousands of methods, but most are variations of the same ${a.capabilities.length} jobs. These pages say how a method becomes code exactly once, how new research turns into work, and what is built and measured next. The build order below is computed from the catalog.</p></section>
      <div id="plan-pages"><p class="muted">Loading the plan pages…</p></div>
      <h2>${ico(I().heading.progress)}Progress</h2>
      <div id="plan-progress"><p class="muted">Loading the progress…</p></div>
      <h2>${ico(I().heading.build_order)}Build order</h2>
      <p class="section-intro">Dependencies first (a capability is <span class="pill ready">${ico(I().status.ready)}ready</span> once everything it builds on is implemented), then priority = √evidence × momentum. ${ready.length} capabilities are ready to start now; <code>make next</code> prints the same list.</p>
      <div class="card" style="overflow-x:auto"><table class="data backlog"><thead><tr><th class="num">#</th><th>Capability</th><th>Layer</th><th>Status</th><th>Builds on</th><th class="num">Evidence</th><th class="num">Momentum</th><th class="num">Priority</th></tr></thead><tbody>
        ${backlog.map((r) => `<tr class="${r.ready ? "ready" : ""}"><td class="num">${r.build_order}</td><td><a href="#/c/${esc(r.capability)}">${esc(r.name)}</a> ${r.ready ? `<span class="pill ready">${ico(I().status.ready)}ready</span>` : ""}</td><td>${ico(I().layer[r.layer])}${esc(layers[r.layer].name)}</td><td>${statusPill(r.status)}</td>
          <td class="small">${r.depends_on.map((d) => `<a href="#/c/${esc(d)}">${esc(caps[d].name)}</a>`).join(", ") || "—"}</td><td class="num">${fmtInt(r.evidence)}</td><td class="num">${esc(fmtX(r.trend))}</td><td class="num">${r.priority_score}</td></tr>`).join("")}
      </tbody></table></div>
      <h2>${ico(I().heading.intake)}Latest intake</h2>
      <div class="card">
        <p>${intake.baseline ? `Baseline build: <b>${fmtInt(intake.new)}</b> sources catalogued. The next <code>make research</code> reports only what changed.` : `<b>${fmtInt(intake.new)}</b> new sources, ${fmtInt(intake.removed)} removed, ${fmtInt(intake.reclassified)} reclassified; ${fmtInt(intake.new_unclassified)} new sources fit no capability yet.`} <a href="#/guide/catalog/generated/intake_report">The intake report</a> has the details, and <a href="#/plan/research-intake">Adding new research</a> what to do with them.</p>
        ${!intake.baseline && Object.keys(intake.by_capability).length ? hbars(Object.entries(intake.by_capability).slice(0, 12).map(([k, v]) => ({ k: caps[k].name, v, href: `#/c/${k}` }))) : ""}
        <h3 style="margin-top:12px">Most frequent terms in unclassified sources</h3>
        <p class="small muted">Candidates for new taxonomy techniques — reviewed by a person, never auto-added.</p>
        <div class="term-cloud">${ins().unmatched_terms.slice(0, 30).map(([term, n]) => `<span>${esc(term)} <b>${n}</b></span>`).join("")}</div>
      </div>`;
    loadDocs().then((d) => {
      const pages = document.getElementById("plan-pages"), progress = document.getElementById("plan-progress");
      if (pages) pages.innerHTML = menuTiles(d.menus, "plan");
      if (progress) { progress.innerHTML = progressCards(d.progress); bindTips(progress); }
    });
    bindTips(main);
  }

  // How far the plan and the implementations are: the numbers of docs/progress.md, drawn as bars.
  function progressBar(name, parts, total, value) {
    const said = parts.map(([, n, label]) => `${fmtInt(n)} ${label}`).join(", ");
    return `<div class="hbar"><div>${name}</div><div class="track stacked" role="img" aria-label="${esc(`${said}, of ${total}`)}" ${tipAttr(`<b>${esc(said)}</b><br>of ${fmtInt(total)}`)}>
        ${parts.map(([kind, n]) => (n ? `<span class="${kind}" style="width:${((100 * n) / total).toFixed(2)}%"></span>` : "")).join("")}</div><div class="v">${value}</div></div>`;
  }
  function progressCards(p) {
    const t = p.totals;
    const phases = p.phases.map((f) => progressBar(`<a href="${esc(f.link)}">${f.id}. ${esc(f.name)}</a>`, [["measured", f.done, "done"]], f.total, `${f.done} of ${f.total}`));
    const layers = p.layers.map((l) => progressBar(`${ico(l.icon)}${esc(l.name)}`, [["measured", l.measured, "measured"], ["built", l.built - l.measured, "built, not measured"]], l.techniques, `${l.built} of ${l.techniques}`));
    const current = p.current.map((c) => `<li><span class="pill">${ico(c.icon)}${esc(c.state)}</span> ${c.link ? `<a href="${esc(c.link)}">${esc(c.what)}</a>` : esc(c.what)}${c.note ? ` <span class="small muted">${esc(sentence(c.note))}.</span>` : ""}</li>`);
    return `<p class="section-intro"><b>${t.built} of ${t.techniques} techniques are built, ${t.measured} of them measured</b> on test data, and <b>${p.answered} of ${p.questions} questions</b> have a first answer.</p>
      <div class="card progress"><h3>Now and next</h3><ul class="current">${current.join("")}</ul></div>
      <div class="grid grid-2">
        <div class="card progress"><h3>The plan, by phase</h3><p class="small muted">Pieces of work that are done.</p><div class="hbars">${phases.join("")}</div></div>
        <div class="card progress"><h3>The techniques, by layer</h3><p class="small muted legend"><span class="key measured"></span>measured <span class="key built"></span>built, not measured yet <span class="key"></span>not there yet</p><div class="hbars">${layers.join("")}</div></div>
      </div>
      <p><a class="btn" href="${esc(p.page)}">Every piece and every capability →</a></p>`;
  }

  // ───────────────────────── sources explorer ─────────────────────────
  function loadTable() {
    if (!state.tablePromise) state.tablePromise = fetch("data/sources.json", { cache: "no-cache" }).then((r) => r.json()).then((t) => { state.table = t; return t; });
    return state.tablePromise;
  }

  function viewSources(params) {
    main.innerHTML = `<section class="hero"><div class="eyebrow">Sources</div><h1>${ico(I().view.Sources)}Every source, classified</h1>
      <p class="lede">Search all ${fmtInt(ins().totals.sources)} sources by text, capability, type, domain and year. Each row links to the original.</p></section>
      <p class="loading">Loading ${fmtInt(ins().totals.sources)} sources…</p>`;
    loadTable().then((table) => renderSources(table, params)).catch(() => { main.querySelector(".loading").textContent = "Could not load data/sources.json — run make research."; });
  }

  function renderSources(table, params) {
    const codes = table.codes, caps = capById();
    const C = Object.fromEntries(table.columns.map((c, i) => [c, i]));
    const opts = (list, nameOf) => list.map((v, i) => `<option value="${i}">${esc(nameOf(v))}</option>`).join("");
    const capOrder = codes.capabilities.map((id, i) => ({ id, i })).sort((p, q) => caps[p.id].name.localeCompare(caps[q.id].name));
    main.innerHTML = `<section class="hero"><div class="eyebrow">Sources</div><h1>${ico(I().view.Sources)}Every source, classified</h1>
      <p class="lede">Search all ${fmtInt(table.rows.length)} sources by text, capability, type, domain and year. Each row links to the original.</p></section>
      <form class="filters" id="filters" role="search" onsubmit="return false">
        <label>Search titles and descriptions<input type="search" name="q" placeholder="e.g. RotatE, text-to-Cypher, Graphiti"></label>
        <label>Capability<select name="cap"><option value="">Any</option>${capOrder.map(({ id, i }) => `<option value="${i}">${esc(caps[id].name)}</option>`).join("")}</select></label>
        <label>Type<select name="kind"><option value="">Any</option>${opts(codes.kinds, kindLabel)}</select></label>
        <label>Domain<select name="dom"><option value="">Any</option>${opts(codes.domains, (d) => facetName("domains", d))}</select></label>
        <label>Sort<select name="sort"><option value="metric">Citations / stars / points</option><option value="year">Newest first</option><option value="title">Title A–Z</option></select></label>
        <div class="row2">
          <label>From <input type="number" name="y0" min="1980" max="2030" placeholder="year"></label>
          <label>to <input type="number" name="y1" min="1980" max="2030" placeholder="year"></label>
          <label><select name="genre"><option value="">Any genre</option>${opts(codes.genres, (g) => facetName("genres", g))}</select></label>
          <label><select name="par"><option value="">Any paradigm</option>${opts(codes.paradigms, (p) => facetName("paradigms", p))}</select></label>
          <label><input type="checkbox" name="unclassified"> Only unclassified</label>
          <label><input type="checkbox" name="noise" checked> Hide spam &amp; generic titles</label>
          <button type="button" class="btn" id="reset">Reset</button>
        </div>
      </form>
      <div class="result-head"><div id="count" class="muted" aria-live="polite"></div></div>
      <ul class="source-list" id="results"></ul>
      <p><button type="button" class="btn" id="more" hidden>Show more</button></p>`;
    const form = document.getElementById("filters");
    if (params.cap) { const i = codes.capabilities.indexOf(params.cap); if (i >= 0) form.cap.value = String(i); }
    if (params.q) form.q.value = params.q;
    if (params.dom) { const i = codes.domains.indexOf(params.dom); if (i >= 0) form.dom.value = String(i); }
    let limit = 50, current = [];
    const results = document.getElementById("results"), count = document.getElementById("count"), more = document.getElementById("more");

    function run() {
      const q = form.q.value.trim().toLowerCase();
      const terms = q ? q.split(/\s+/) : [];
      const cap = form.cap.value === "" ? -1 : +form.cap.value;
      const kind = form.kind.value === "" ? -1 : +form.kind.value;
      const dom = form.dom.value === "" ? -1 : +form.dom.value;
      const genre = form.genre.value === "" ? -1 : +form.genre.value;
      const par = form.par.value === "" ? -1 : +form.par.value;
      const y0 = +form.y0.value || 0, y1 = +form.y1.value || 9999;
      const onlyUn = form.unclassified.checked, hideNoise = form.noise.checked;
      current = table.rows.filter((r) => {
        if (hideNoise && r[C.flags]) return false;
        if (cap >= 0 && !r[C.capabilities].includes(cap)) return false;
        if (onlyUn && r[C.capabilities].length) return false;
        if (kind >= 0 && r[C.kind] !== kind) return false;
        if (dom >= 0 && !r[C.domains].includes(dom)) return false;
        if (genre >= 0 && !r[C.genres].includes(genre)) return false;
        if (par >= 0 && !r[C.paradigms].includes(par)) return false;
        if ((y0 || y1 < 9999) && (!r[C.year] || r[C.year] < y0 || r[C.year] > y1)) return false;
        if (terms.length) { const hay = (r[C.title] + " " + r[C.description] + " " + r[C.byline]).toLowerCase(); if (!terms.every((t) => hay.includes(t))) return false; }
        return true;
      });
      const sort = form.sort.value;
      current.sort(sort === "year" ? (p, q) => q[C.year] - p[C.year] || q[C.metric] - p[C.metric] : sort === "title" ? (p, q) => p[C.title].localeCompare(q[C.title]) : (p, q) => q[C.metric] - p[C.metric] || q[C.year] - p[C.year]);
      limit = 50;
      draw();
      const hash = new URLSearchParams();
      if (cap >= 0) hash.set("cap", codes.capabilities[cap]);
      if (dom >= 0) hash.set("dom", codes.domains[dom]);
      if (q) hash.set("q", q);
      history.replaceState(null, "", "#/sources" + (hash.toString() ? "?" + hash : ""));
    }

    function metricOf(r) {
      const kind = codes.kinds[r[C.kind]], v = r[C.metric];
      if (!v) return "";
      return fmtInt(v) + (kind === "paper" ? " citations" : kind === "repository" ? " stars" : kind === "discussion" ? " points" : kind === "dataset" || kind === "model" ? " downloads/mo" : "");
    }

    function draw() {
      count.textContent = `${fmtInt(current.length)} sources match`;
      results.innerHTML = current.slice(0, limit).map((r) => {
        const kind = codes.kinds[r[C.kind]];
        const meta = [kindLabel(kind), codes.channels[r[C.channel]], r[C.byline], r[C.year] || "", metricOf(r), r[C.evidence] === 1 ? "classified via search topic" : ""].filter(Boolean).map(esc).join(" · ");
        const tags = r[C.capabilities].map((i) => `<a class="tag" href="#/c/${esc(codes.capabilities[i])}">${esc(caps[codes.capabilities[i]].name)}</a>`).join("");
        const doms = r[C.domains].map((i) => `<span class="tag">${esc(facetName("domains", codes.domains[i]))}</span>`).join("");
        return `<li><div class="t"><a href="${esc(safeUrl(r[C.url]))}" target="_blank" rel="noopener noreferrer">${esc(r[C.title])}</a></div><div class="m">${meta}</div>${r[C.description] ? `<div class="d">${esc(r[C.description])}</div>` : ""}<div>${tags}${doms}</div></li>`;
      }).join("") || `<li class="muted">No sources match these filters. <button type="button" class="table-toggle" id="clear-inline">Clear filters</button></li>`;
      more.hidden = current.length <= limit;
      const clr = document.getElementById("clear-inline");
      if (clr) clr.addEventListener("click", reset);
    }
    function reset() { form.reset(); form.noise.checked = true; run(); }
    let timer;
    form.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(run, 160); });
    document.getElementById("reset").addEventListener("click", reset);
    more.addEventListener("click", () => { limit += 100; draw(); });
    run();
  }

  // ───────────────────────── documentation (data/docs.json, written by `make docs`) ─────────────────────────
  // The Markdown in docs/ is the only source; these views show it inside the atlas, as the research is shown.
  function loadDocs() {
    if (!state.docsPromise) {
      state.docsPromise = fetch("data/docs.json", { cache: "no-cache" })
        .then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); })
        .then((d) => { state.docs = d; return d; });
    }
    return state.docsPromise.catch((err) => {
      main.innerHTML = `<p>Could not load <code>data/docs.json</code>. Run <code>make docs</code>, then serve the repository with <code>make atlas</code>.</p>`;
      throw err;
    });
  }

  const SECTION_HOME = { guide: ["#/guide", "Guide"], plan: ["#/plan", "Plan"], concepts: ["#/landscape", "Concepts & techniques"], results: ["#/", "Findings"] };
  const sentence = (t) => (t ? t[0].toUpperCase() + t.slice(1) : "");
  const docTile = (section, p) => `<a class="tile" href="#/${section}/${p.id}"><div class="name">${esc(p.label)}</div><div class="summary">${p.summary}</div></a>`;
  const menuTiles = (menus, section) => menus.filter((m) => m.section === section).map((m, i) => `
      ${i ? `<h2>${esc(m.title)}</h2>` : ""}<div class="tiles">${m.pages.map((p) => docTile(section, p)).join("")}</div>`).join("");

  function viewGuide() {
    loadDocs().then((d) => {
      main.innerHTML = `
        <section class="hero"><div class="eyebrow">Guide</div><h1>${ico(I().view.Guide)}Using the repository</h1>
          <p class="lede">How to install it, build a graph, find a command or a file, and fix an error. Each topic is written once, in <code>docs/</code>, and <code>make docs</code> brings it here. Start with the first page.</p></section>
        ${menuTiles(d.menus, "guide")}`;
      setFooter(`Written in <a href="../docs/"><code>docs/</code></a> and shown here by <code>make docs</code>; the menus are the tables in <a href="../docs/README.md"><code>docs/README.md</code></a>.`);
    });
  }

  function viewDoc(section, id, at) {
    loadDocs().then((d) => {
      const page = d.pages[id];
      if (!page) { main.innerHTML = `<p>There is no page <code>${esc(id)}</code>. <a href="#/guide">Back to the guide</a>.</p>`; return; }
      if (state.shownDoc !== id) {
        const [homeHref, homeName] = SECTION_HOME[page.section] || SECTION_HOME.guide;
        const run = id.match(/^reports\/benchmarks\/([^/]+)\/./);
        const crumbs = [`<a href="${homeHref}">${ico(I().view[homeName])}${esc(homeName)}</a>`];
        if (run && d.pages[`reports/benchmarks/${run[1]}`]) crumbs.push(`<a href="#/results/reports/benchmarks/${esc(run[1])}">${esc(run[1])} runs</a>`);
        const menu = d.menus.find((m) => m.pages.some((p) => p.id === id));
        const order = menu ? menu.pages : [];
        const at_ = order.findIndex((p) => p.id === id);
        const link = (p, cls, text) => `<a class="${cls}" href="#/${menu.section}/${p.id}">${text}</a>`;
        const pager = at_ < 0 ? "" : `<nav class="pager" aria-label="Reading order">${at_ > 0 ? link(order[at_ - 1], "prev", `← ${esc(order[at_ - 1].label)}`) : ""}${at_ + 1 < order.length ? link(order[at_ + 1], "next", `${esc(order[at_ + 1].label)} →`) : ""}</nav>`;
        const toc = page.toc.length > 1 ? `<aside class="doc-toc" aria-label="On this page"><div class="eyebrow">On this page</div><ul>${page.toc.map(([slug, text]) => `<li><a href="#/${page.section}/${id}?at=${encodeURIComponent(slug)}">${esc(text)}</a></li>`).join("")}</ul></aside>` : "";
        main.innerHTML = `<div class="crumbs">${crumbs.join(" › ")}</div><div class="doc-layout${toc ? " with-toc" : ""}"><article class="doc">${page.html}</article>${toc}</div>${pager}`;
        state.shownDoc = id;
      }
      document.title = `${page.label} — KG Research Atlas`;
      setFooter(`Written in <a href="../${encodeURI(page.source)}"><code>${esc(page.source)}</code></a> and shown here by <code>make docs</code>; edit the Markdown, not this page.`);
      requestAnimationFrame(() => {
        const target = at && document.getElementById(at);
        if (target) target.scrollIntoView(); else window.scrollTo(0, 0);
      });
    });
  }

  const metricName = (m) => sentence(m.replace(/_/g, " ").replace(/\bf1\b/, "F1").replace(/\bb3\b/, "B³").replace(/ ms$/, " time, ms"));
  const plural = (word) => (word.endsWith("y") ? `${word.slice(0, -1)}ies` : `${word}s`);
  // How a result is drawn: a share as points from 0, a time as milliseconds on a log scale. Its text comes with the data.
  function measuredScale(g) {
    const ends = g.techniques.flatMap((t) => t.ci95);
    if (g.unit === "points") {
      const top = Math.min(1, Math.ceil(Math.max(...ends) * 10) / 10) || 1;
      return { at: (v) => (100 * v) / top, title: `On a scale of 0 to ${Math.round(100 * top)}` };
    }
    const log = (v) => (g.unit === "log10 ms" ? v : Math.log10(v));
    const low = Math.floor(Math.min(...ends.map(log))), high = Math.max(low + 1, Math.ceil(Math.max(...ends.map(log))));
    const power = (n) => (n < 0 ? String(10 ** n) : fmtInt(10 ** n));
    return { at: (v) => (100 * (log(v) - low)) / (high - low), title: `On a log scale, ${power(low)} to ${power(high)} ms` };
  }
  function measuredGroup(m, g) {
    const { at, title } = measuredScale(g);
    const names = g.techniques.map((t) => t.name.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
    const statement = esc(g.decision.statement).replace(new RegExp(`(?<![\\w.])(${names.join("|")})(?![\\w.]*\\w)`, "g"), "<code>$1</code>");
    const rows = g.techniques.map((t) => `<tr class="${t.name === g.decision.named ? "named" : ""}">
        <td><code>${esc(t.name)}</code>${t.name === m.control ? ' <span class="small muted">control</span>' : ""}</td>
        <td class="num">${esc(t.shown[0])}</td><td class="num">${esc(t.shown[1])}–${esc(t.shown[2])}</td>
        <td><div class="interval" title="Estimate and 95% interval. ${title}"><span class="ci" style="left:${at(t.ci95[0]).toFixed(2)}%;width:${(at(t.ci95[1]) - at(t.ci95[0])).toFixed(2)}%"></span><span class="pt" style="left:${at(t.estimate).toFixed(2)}%"></span></div></td>
        ${m.limit ? `<td class="num">${esc(t.limited)}${t.within_limit ? "" : ' <span class="small muted">over the limit</span>'}</td>` : ""}
        <td class="num">${esc(String(Number(Number(t.cost).toPrecision(3))))}</td></tr>`).join("");
    return `${m.groups.length > 1 ? `<h4>${esc(sentence(g.group.replace(/_/g, " ")))}</h4>` : ""}
      <p><b>Decision:</b> ${statement}.</p>
      <div style="overflow-x:auto"><table class="data"><thead><tr><th>Technique</th><th class="num">${esc(metricName(g.metric))}</th><th class="num">95% interval</th><th>${title}</th>${m.limit ? `<th class="num">${esc(metricName(m.limit.statistic))}</th>` : ""}<th class="num">${esc(sentence(m.cost))}</th></tr></thead><tbody>${rows}</tbody></table></div>
      <p class="small muted">${fmtInt(g.items)} ${esc(plural(m.item))} of ${esc(g.source)}, test split${g.lower_is_better ? "; lower is better" : ""}.</p>`;
  }
  function measuredCards(list) {
    if (!list.length) return `<p class="muted">No benchmark has run on its test split yet.</p>`;
    return list.map((m) => {
      const margin = m.groups[0].unit === "log10 ms" ? `Times closer than a factor of ${(10 ** m.margin).toFixed(2)}` : `Differences inside ±${(100 * m.margin).toFixed(1)} points`;
      return `<article class="card conclusion measured" id="measured-${esc(m.benchmark)}">
        <div class="num">${esc(m.benchmark)} v${esc(m.version)} · measured ${esc(m.date)}</div>
        <h3>${esc(m.question)}</h3>
        ${m.note ? `<p class="caution">${ico(I().heading.caution)}<b>Read with care:</b> ${esc(m.note)}</p>` : ""}
        ${m.groups.map((g) => measuredGroup(m, g)).join("")}
        <p class="small muted">${margin} count as no difference.${m.limit ? ` A technique can only be named when its ${esc(metricName(m.limit.statistic).toLowerCase())} is surely below ${(100 * m.limit.below).toFixed(1)}, however high it scores.` : ""}</p>
        <div class="links"><a class="btn" href="${esc(m.report)}">Report</a><a class="btn" href="${esc(m.conclusion)}">Conclusion and limits</a><a class="btn" href="${esc(m.runs)}">Every run</a></div>
      </article>`;
    }).join("");
  }

  // ───────────────────────── router ─────────────────────────
  function route() {
    hideTip();
    tips.length = 0;
    const hash = location.hash.replace(/^#/, "") || "/";
    const [path, query] = hash.split("?");
    const params = Object.fromEntries(new URLSearchParams(query || ""));
    const parts = path.split("/").filter(Boolean).map(decodeURIComponent);
    const NAV = { c: "landscape", concepts: "landscape", results: "overview" };
    const name = NAV[parts[0]] || parts[0] || "overview";
    const isDoc = ["guide", "plan", "concepts", "results"].includes(parts[0]) && parts.length > 1;
    document.querySelectorAll(".nav a").forEach((a) => { if (a.dataset.route === name) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current"); });
    if (!isDoc) { state.shownDoc = null; setFooter(RESEARCH_FOOTER); }
    if (isDoc) viewDoc(parts[0], parts.slice(1).join("/"), params.at);
    else if (parts[0] === "c" && parts[1]) { viewCapability(parts[1]); document.title = `${(capById()[parts[1]] || { name: "Capability" }).name} — KG Research Atlas`; }
    else if (parts[0] === "landscape" || parts[0] === "concepts") { viewLandscape(); document.title = "Concepts & techniques — KG Research Atlas"; }
    else if (parts[0] === "sources") { viewSources(params); document.title = "Sources — KG Research Atlas"; }
    else if (parts[0] === "plan") { viewPlan(); document.title = "Plan — KG Research Atlas"; }
    else if (parts[0] === "guide") { viewGuide(); document.title = "Guide — KG Research Atlas"; }
    else { viewOverview(); document.title = "Knowledge Graph Research Atlas"; }
    if (!isDoc && !(parts[0] === "sources" && state.table)) window.scrollTo(0, 0);
    if (!isDoc) main.focus({ preventScroll: true });
  }

  window.addEventListener("hashchange", route);
  fetch("data/atlas.json", { cache: "no-cache" })
    .then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then((atlas) => { state.atlas = atlas; route(); })
    .catch(() => { main.innerHTML = `<p>Could not load <code>data/atlas.json</code>. Run <code>make research</code>, then serve this folder over HTTP (<code>make atlas</code>).</p>`; });
})();
