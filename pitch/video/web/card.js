// Cards: fill every [data-fact] from /video/numbers.json (written by tools/numbers.py at make time; never typed by
// hand), mount Hemy's real character (the product's rig, through the product's adapter) where a [data-hemy] host
// exists, and run the card's timeline when the recorder calls V.start(timeline).
//   <b data-fact="attacks_alone" data-form="text"></b>   forms: text, words, pct, miss, bound, k, n, nf, bar, label
//   <div class="step" data-at="8.0">  becomes .lit at 8.0 s after V.start()
//   <i data-bar="reader_8b"></i>       a bar whose width is the fact's rate (k/n), for the small charts
//   [data-run-mode="hemy"] / [data-run-engine="eleven"]  shown only in that film (run.json)
// timeline = {hemy: [{at, do}], speak: [{start, end}]}: do = a loop state (setState) or a one-shot (play); during
// each speak window the mouth moves (setSpeaking). Every class change of the rig is logged in window.__anim with
// Date.now(), so the recorder knows exactly which animation was on screen when.
import { mountCharacter } from '/static/shared/character.js';

const LOOPS = ['idle', 'sleep', 'listen', 'talk', 'think', 'work', 'reassure', 'sad'];
window.__anim = window.__anim || [];

function watch(host) {
  const svg = host.querySelector('svg');
  if (!svg) return;
  const snap = () => Array.prototype.filter.call(svg.classList, (c) => /^hm-(state|play)-|^hm-speaking$/.test(c));
  let last = '';
  const log = () => { const s = snap(); const k = s.join(' '); if (k !== last) { last = k; window.__anim.push({ t: Date.now(), on: s, where: host.dataset.hemyName || 'card' }); } };
  new MutationObserver(log).observe(svg, { attributes: true, attributeFilter: ['class'] });
  log();
}

const ready = (async () => {
  let facts = {};
  let setting = {};
  try { const nj = await (await fetch('/video/numbers.json', { cache: 'no-cache' })).json(); facts = nj.facts || {}; setting = nj.setting || {}; } catch (e) { facts = {}; }
  window.__facts = facts;
  // the setting the simulated rates were measured in (EVAL 'must not' 2): <span data-setting="column|words">
  for (const el of document.querySelectorAll('[data-setting]')) el.textContent = setting[el.dataset.setting] || '';
  for (const el of document.querySelectorAll('[data-if-setting]')) el.style.display = setting.column ? '' : 'none';
  let run = {};
  try { run = await (await fetch('/video/run.json', { cache: 'no-cache' })).json(); } catch (e) { run = {}; }
  const mode = run.mode || 'hemy';
  const engine = run.note_engine || run.engine || 'eleven';
  document.documentElement.dataset.mode = mode;
  document.documentElement.dataset.engine = engine;
  for (const el of document.querySelectorAll('[data-run-voice]')) el.classList.toggle('on', el.dataset.runVoice === run.voice);
  for (const el of document.querySelectorAll('[data-run-mode]')) el.style.display = el.dataset.runMode === mode ? '' : 'none';
  for (const el of document.querySelectorAll('[data-run-engine]')) el.style.display = el.dataset.runEngine.split(',').includes(engine) ? '' : 'none';
  for (const el of document.querySelectorAll('[data-fact]')) {
    const f = facts[el.dataset.fact];
    const form = el.dataset.form || 'text';
    if (!f || f.state !== 'ok') { el.textContent = 'pending'; el.classList.add('pending'); el.closest('[data-needs]') && el.closest('[data-needs]').classList.add('is-pending'); continue; }
    const v = f[form];
    el.textContent = (v === undefined || v === null || v === '') ? '' : String(v);
  }
  for (const el of document.querySelectorAll('[data-bar]')) {
    const f = facts[el.dataset.bar];
    if (!f || f.state !== 'ok' || !f.n) { el.style.setProperty('--w', '0'); el.classList.add('pending'); continue; }
    el.style.setProperty('--w', String(f.k / f.n));
  }
  for (const el of document.querySelectorAll('[data-bar-line]')) {
    const f = facts[el.dataset.barLine];
    const m = f && f.state === 'ok' && /([0-9.]+)%/.exec(f.bar || '');
    if (!m) { el.style.display = 'none'; continue; }
    el.style.setProperty('--x', String(parseFloat(m[1]) / 100));
  }
  // a row that needs a fact and has none says so in words
  for (const row of document.querySelectorAll('[data-needs]')) {
    const miss = row.dataset.needs.split(',').filter(Boolean).some((n) => !facts[n] || facts[n].state !== 'ok');
    row.classList.toggle('is-pending', miss);
  }
  // the film leaves out a number that is not measured yet: such rows are hidden (card.css .is-pending), and an
  // element with data-if-pending is shown only while at least one row is hidden
  const anyPending = !!document.querySelector('[data-needs].is-pending');
  for (const el of document.querySelectorAll('[data-if-pending]')) el.style.display = anyPending ? '' : 'none';
  const hosts = [];
  for (const host of document.querySelectorAll('[data-hemy]')) {
    try {
      const h = await mountCharacter(host, { placement: 'hero', state: host.dataset.hemy || 'idle' });
      if (h.setNight) h.setNight(true);
      watch(host);
      hosts.push(h);
    } catch (e) { /* the adapter shows its own placeholder */ }
  }
  window.__hemys = hosts;
  await document.fonts.ready;
  return true;
})();

function act(h, name) {
  if (!h) return;
  if (LOOPS.includes(name) || name === 'wake') h.setState(name);   // wake: wake -> greet -> listen (the rig's chain)
  else h.play(name);
}

window.V = window.V || {};
window.V.ready = () => ready;
window.V.start = (timeline) => {
  const t0 = performance.now();
  window.__t0 = Date.now();
  for (const el of document.querySelectorAll('[data-at]')) {
    setTimeout(() => el.classList.add('lit'), parseFloat(el.dataset.at) * 1000);
  }
  const h = window.__hemys && window.__hemys[0];
  const tl = timeline || {};
  for (const a of tl.hemy || []) setTimeout(() => act(h, a.do), a.at * 1000);
  for (const w of tl.speak || []) {
    setTimeout(() => h && h.setSpeaking(true), w.start * 1000);
    setTimeout(() => h && h.setSpeaking(false), w.end * 1000);
  }
  // look at what is being explained, when the card asks for it: data-look-at="3.4:0.8,0.1"
  for (const el of document.querySelectorAll('[data-look]')) {
    el.dataset.look.split(';').forEach((pair) => {
      const [t, xy] = pair.split(':');
      const [x, y] = xy.split(',').map(Number);
      setTimeout(() => h && h.lookAt(x, y), parseFloat(t) * 1000);
    });
  }
  return t0;
};
