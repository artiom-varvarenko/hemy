// Places type by its ink, not by its box, so edges and baselines are exact.
// Attributes on any element inside .page (values in the page's unit: data-unit="mm" or "px"):
//   data-fit="W"   font-size so the widest line's ink is exactly W wide
//   data-x="X"     every line's ink starts at X (plus data-optical, per line)
//   data-cap="Y"   the first line's cap top sits at Y
//   data-base="Y"  the last line's baseline sits at Y
// When done, <body data-ready="1">.
const MM = 96 / 25.4;
const ctx = document.createElement('canvas').getContext('2d');

function stretchKeyword(pct) {
  const p = parseFloat(pct) || 100;
  const map = [[50, 'ultra-condensed'], [62.5, 'extra-condensed'], [75, 'condensed'], [87.5, 'semi-condensed'],
    [100, 'normal'], [112.5, 'semi-expanded'], [125, 'expanded'], [150, 'extra-expanded'], [200, 'ultra-expanded']];
  let best = map[0];
  for (const m of map) if (Math.abs(m[0] - p) < Math.abs(best[0] - p)) best = m;
  return best[1];
}

function setCtx(el, sizePx) {
  const cs = getComputedStyle(el);
  ctx.font = `${cs.fontWeight} ${sizePx}px ${cs.fontFamily}`;
  ctx.fontStretch = stretchKeyword(cs.fontStretch);
  const ls = cs.letterSpacing === 'normal' ? 0 : parseFloat(cs.letterSpacing) * sizePx / parseFloat(cs.fontSize);
  ctx.letterSpacing = ls + 'px';
  return cs;
}

function lines(el) {
  return el.innerHTML.split(/<br\s*\/?>/i).map(s => {
    const d = document.createElement('div'); d.innerHTML = s; return d.textContent;
  });
}

function ink(el, text, sizePx) {
  setCtx(el, sizePx);
  const m = ctx.measureText(text);
  return { left: -m.actualBoundingBoxLeft, right: m.actualBoundingBoxRight, width: m.actualBoundingBoxRight + m.actualBoundingBoxLeft };
}

function capHeight(el, sizePx) {
  setCtx(el, sizePx);
  return ctx.measureText('H').actualBoundingBoxAscent;
}

function layout() {
  // fit first (changes the size), then place.
  // data-fit="W" or data-fit="W group": every element of a group (across pages) gets the size of the widest ink in the group
  const groups = {};
  for (const el of document.querySelectorAll('[data-fit]')) {
    const k = el.closest('.page').dataset.unit === 'mm' ? MM : 1;
    const [w, g] = el.dataset.fit.split(/\s+/);
    const key = g || ('_' + Math.random());
    (groups[key] = groups[key] || { target: parseFloat(w) * k, els: [] }).els.push(el);
  }
  for (const key in groups) {
    const { target, els } = groups[key];
    let widest = 0;
    for (const el of els) for (const t of lines(el)) widest = Math.max(widest, ink(el, t, 100).width);
    for (const el of els) el.style.fontSize = (100 * target / widest) + 'px';
  }
  for (const page of document.querySelectorAll('.page')) {
    const k = page.dataset.unit === 'mm' ? MM : 1;
    for (const el of page.querySelectorAll('[data-x],[data-cap],[data-base]')) {
      const size = parseFloat(getComputedStyle(el).fontSize);
      if (el.dataset.x !== undefined) {
        // every line's ink starts at X: wrap lines in blocks and shift each by its own side bearing
        // data-optical="a b ...": per-line optical shift in the page unit (negative = hang into the margin; for A, W, round letters)
        const ls = lines(el);
        const bear = ls.map(t => ink(el, t, size).left);
        const opt = ls.map((_, i) => (parseFloat((el.dataset.optical || '').split(/\s+/)[i]) || 0) * k);
        if (ls.length > 1 && !el.dataset.wrapped) {
          el.innerHTML = el.innerHTML.split(/<br\s*\/?>/i).map(h => `<span class="ln">${h}</span>`).join('');
          el.dataset.wrapped = '1';
          [...el.querySelectorAll('.ln')].forEach((sp, i) => { sp.style.display = 'block'; sp.style.marginLeft = (bear[0] - bear[i] + opt[i] - opt[0]) + 'px'; });
        }
        el.style.left = (parseFloat(el.dataset.x) * k - bear[0] + opt[0]) + 'px';
      }
      if (el.dataset.cap !== undefined || el.dataset.base !== undefined) {
        const a = document.createElement('span'); a.className = 'probe';
        const z = document.createElement('span'); z.className = 'probe';
        const lns = el.querySelectorAll('.ln');
        const first = lns.length ? lns[0] : el, last = lns.length ? lns[lns.length - 1] : el;
        first.insertBefore(a, first.firstChild); last.appendChild(z);
        el.style.top = '0px';
        const firstBase = a.offsetTop, lastBase = z.offsetTop;
        a.remove(); z.remove();
        if (el.dataset.cap !== undefined) {
          el.style.top = (parseFloat(el.dataset.cap) * k - (firstBase - capHeight(el, size))) + 'px';
        } else {
          el.style.top = (parseFloat(el.dataset.base) * k - lastBase) + 'px';
        }
      }
    }
  }
  document.body.dataset.ready = '1';
}

document.fonts.ready.then(() => requestAnimationFrame(layout));
