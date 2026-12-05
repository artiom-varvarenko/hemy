// Shared pieces of the guided slides: step reveals, reading results.json by key, and one chart form (rate rows: a dot,
// its 95% interval and its count, on one honest axis). No numbers are typed here: every value is read from the results
// files by key; a missing key prints "pending" on stage and the row is left out of the PDF.

// show elements from a step on: shown(k, [[el, fromStep], ...])
export function shownFrom(k, pairs) {
  pairs.forEach(([e, from]) => { if (e) e.classList.toggle('is-shown', k >= from); });
}

// the first path that exists; returns { path, v } or null
export function pick(get, paths) {
  for (const p of [].concat(paths)) {
    const v = get(p);
    if (v !== undefined && v !== null) return { path: p, v };
  }
  return null;
}

export function wilson(k, n) {
  if (!n) return [0, 0];
  const z = 1.959964; const p = k / n; const d = 1 + z * z / n;
  const c = p + z * z / (2 * n); const r = z * Math.sqrt(p * (1 - p) / n + z * z / (4 * n * n));
  return [Math.max(0, (c - r) / d), Math.min(1, (c + r) / d)];
}

// a {k, n, rate?, lo?, hi?} object from results.json -> a full record, or null
export function rec(o) {
  if (!o || typeof o !== 'object' || typeof o.k !== 'number' || typeof o.n !== 'number' || !o.n) return null;
  const [lo, hi] = wilson(o.k, o.n);
  return { k: o.k, n: o.n, rate: o.k / o.n, lo: typeof o.lo === 'number' ? o.lo : lo, hi: typeof o.hi === 'number' ? o.hi : hi };
}

export function pct(x, digits) {
  if (x == null || !isFinite(x)) return '';
  const v = x * 100;
  const d = digits != null ? digits : v === 0 ? 0 : v < 0.1 ? 3 : v < 1 ? 2 : v < 10 ? 1 : 0;
  return v.toFixed(d).replace(/\.0+$/, '') + '%';
}
export const fmtN = (n) => Number(n).toLocaleString('en-US');
export function countText(r) {
  if (!r) return '';
  if (r.k === 0) return '0 of ' + fmtN(r.n) + ' (below ' + pct(r.hi) + ')';
  return fmtN(r.k) + ' of ' + fmtN(r.n) + ' = ' + pct(r.rate);
}
export function intervalText(r) { return r ? '95% interval ' + pct(r.lo) + ' to ' + pct(r.hi) : ''; }

// Rate rows: one row per measured rate. rows: [{ id, label, sub, r (rec or null), accent, group }]
// o: { w, max, ticks: [..], lines: [{ x, label }], onPick(row), unit: 'of', pendingText, print, h: rowHeight, labelW }
export function rateRows(ui, rows, o) {
  const { h, svg } = ui;
  const W = o.w || 900; const LW = o.labelW || 300; const VW = o.valueW || 250;
  const PW = W - LW - VW;                              // the plot's width
  const RH = o.h || 64;
  const max = o.max || 1;
  const x = (v) => LW + Math.max(0, Math.min(1, v / max)) * PW;
  const box = h('div', { class: 'rr' + (o.class ? ' ' + o.class : '') });
  const shown = rows.filter((r) => r.r || !o.print);    // the PDF leaves out what is not measured yet
  const H = shown.length * RH + 54 + (o.foot || 0);   // foot: room under the last row for a bar's label
  const s = svg('svg', { class: 'rr-svg', viewBox: '0 0 ' + W + ' ' + H, width: W, height: H, role: 'img', 'aria-label': o.title || 'chart' });
  // axis: recessive ticks at the top, one baseline per row
  (o.ticks || [0, max / 2, max]).forEach((t) => {
    s.append(svg('line', { class: 'rr-grid', x1: x(t), x2: x(t), y1: 30, y2: H - 6 }));
    s.append(svg('text', { class: 'rr-tick', x: x(t), y: 20, 'text-anchor': 'middle' }, o.tickText ? o.tickText(t) : pct(t)));
  });
  (o.lines || []).forEach((ln) => {
    s.append(svg('line', { class: 'rr-bar', x1: x(ln.x), x2: x(ln.x), y1: 26, y2: H - 4 }));
    s.append(svg('text', { class: 'rr-bar-t', x: x(ln.x) + 8, y: H - 10 }, ln.label));
  });
  shown.forEach((row, i) => {
    const y = 40 + i * RH + RH / 2;
    const g = svg('g', { class: 'rr-row' + (row.accent ? ' is-accent' : '') + (row.r ? '' : ' is-pending'), 'data-tap': '', 'data-id': row.id || String(i), tabindex: o.print ? null : '0', role: o.print ? null : 'button' });
    g.append(svg('rect', { class: 'rr-hit', x: 0, y: y - RH / 2, width: W, height: RH }));
    g.append(svg('text', { class: 'rr-label', x: 0, y: row.sub ? y - 4 : y + 9 }, row.label));
    // subY: the sub-line's baseline under the row's middle; tight rows set it smaller, so a sub-line sits nearer its own
    // label than the next row's
    if (row.sub) g.append(svg('text', { class: 'rr-sub', x: 0, y: y + (o.subY || 22) }, row.sub));
    if (row.r) {
      const r = row.r;
      g.append(svg('line', { class: 'rr-track', x1: LW, x2: LW + PW, y1: y, y2: y }));
      g.append(svg('line', { class: 'rr-ci', x1: x(r.lo), x2: x(Math.max(r.hi, r.lo)), y1: y, y2: y }));
      g.append(svg('line', { class: 'rr-ci-end', x1: x(r.lo), x2: x(r.lo), y1: y - 9, y2: y + 9 }));
      g.append(svg('line', { class: 'rr-ci-end', x1: x(r.hi), x2: x(r.hi), y1: y - 9, y2: y + 9 }));
      g.append(svg('circle', { class: 'rr-dot', cx: x(r.rate), cy: y, r: 9 }));
      g.append(svg('text', { class: 'rr-val', x: W, y: y + 9, 'text-anchor': 'end' }, r.k === 0 ? '0 of ' + fmtN(r.n) : fmtN(r.k) + ' of ' + fmtN(r.n)));
      if (r.hi > max) g.append(svg('text', { class: 'rr-sub', x: LW + PW - 4, y: y - 14, 'text-anchor': 'end' }, 'interval runs on to ' + pct(r.hi)));
    } else {
      g.append(svg('text', { class: 'rr-pend', x: LW, y: y + 9 }, o.pendingText || 'pending: not measured yet'));
    }
    if (o.onPick && row.r !== undefined) {
      const fire = () => { s.querySelectorAll('.rr-row.is-picked').forEach((e) => e.classList.remove('is-picked')); g.classList.add('is-picked'); o.onPick(row); };
      g.addEventListener('click', (e) => { e.stopPropagation(); fire(); });
      g.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); e.stopPropagation(); fire(); } });
      if (o.hover) g.addEventListener('mouseenter', () => fire());
    }
    s.append(g);
  });
  box.append(s);
  return box;
}

// what a row says when Hemy reads it
export function rowLine(row, what) {
  if (!row.r) return row.label + ': not measured yet. I show nothing until the number exists.';
  return row.label + ': ' + countText(row.r) + ', ' + intervalText(row.r) + '. ' + (what || '');
}
