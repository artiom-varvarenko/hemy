// Hemy character adapter (docs/CONTRACT.md section 11). Kiosk role. Chrome/WebView 106-safe ES module, no dependencies.
//
//   import { mountCharacter } from '/static/shared/character.js';
//   const hemy = await mountCharacter(document.getElementById('hemy'), { placement: 'hero' });
//   hemy.setState('listen'); hemy.play('nod'); hemy.setSpeaking(true); hemy.lookAt(0.4, -0.2);
//   hemy.setPlacement('companion', rect)   // rect (optional): {left, top, width, height} in px; the host FLIPs there (600 ms)
//   hemy.setNight(true)
//
// The art lives in /static/shared/character/ (character workflow; this file never writes there). Formats read from
// character.json: "svg-rig" (preferred), "svg", "lottie", "frames", "video". If character.json is missing or broken,
// a built-in placeholder is shown: the hotel's black key card with two pill eyes (design/DECISION.md section 8).
// Only transform and opacity are animated. prefers-reduced-motion turns every loop and flight off.

const BASE = '/static/shared/character/';
const REDUCED = typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
const DEFAULT_FALLBACKS = { celebrate: 'happy', wake: 'greet', goodbye: 'greet', work: 'think', sad: 'reassure', confused: 'think' };
const DEFAULT_LOOPS = ['idle', 'sleep', 'listen', 'talk', 'think', 'work', 'reassure', 'sad'];
const DEFAULT_ONESHOTS = ['wake', 'greet', 'goodbye', 'happy', 'celebrate', 'nod', 'wink', 'surprised', 'confused', 'point'];
const DEFAULT_THEN = { wake: 'greet', greet: 'listen', celebrate: 'happy' };
const FLIGHT_MS = 600;
const FLIGHT_EASE = 'cubic-bezier(.65,0,.35,1)';

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function fetchText(url, ms = 4000) {
  const ctrl = new AbortController();
  const t = setTimeout(() => ctrl.abort(), ms);
  try {
    const r = await fetch(url, { cache: 'no-cache', signal: ctrl.signal });
    if (!r.ok) throw new Error('HTTP ' + r.status + ' ' + url);
    return await r.text();
  } finally { clearTimeout(t); }
}

// Parse SVG text into a live, script-free <svg> element.
function parseSvg(text) {
  const doc = new DOMParser().parseFromString(text, 'image/svg+xml');
  const svg = doc.documentElement;
  if (!svg || svg.nodeName.toLowerCase() !== 'svg' || doc.getElementsByTagName('parsererror').length) throw new Error('not an svg');
  Array.prototype.slice.call(svg.querySelectorAll('script, foreignObject')).forEach((n) => n.remove());
  Array.prototype.slice.call(svg.querySelectorAll('*')).concat([svg]).forEach((el) => {
    Array.prototype.slice.call(el.attributes).forEach((a) => { if (/^on/i.test(a.name)) el.removeAttribute(a.name); });
  });
  const node = document.importNode(svg, true);
  node.setAttribute('width', '100%');
  node.setAttribute('height', '100%');
  if (!node.getAttribute('preserveAspectRatio')) node.setAttribute('preserveAspectRatio', 'xMidYMax meet');
  node.setAttribute('aria-hidden', 'true');
  node.style.display = 'block';
  node.style.overflow = 'visible';
  return node;
}

function layer(host) {
  const d = document.createElement('div');
  d.style.cssText = 'position:absolute;left:0;top:0;width:100%;height:100%';
  host.appendChild(d);
  return d;
}

// ------------------------------------------------------------------------------------------------ formats
// Each format returns an implementation: { aspect, loops:Set, oneshots:Set, showLoop(name), oneshot(name)->Promise,
// speaking(on), look(x,y), night(on), placement(name), destroy() }.

async function svgRig(host, m) {
  const node = parseSvg(await fetchText(BASE + m.src));
  const root = layer(host);
  root.appendChild(node);
  const loops = new Set(m.states || DEFAULT_LOOPS);
  const oneshots = new Set(m.oneshots || []);
  const ms = m.oneshot_ms || {};
  let loop = null;
  const runs = {};   // the playing run of each one-shot, so an older run's timer never ends a newer run
  const lookEl = node.querySelector('.hm-pupils') || node.querySelector('.hm-eyes');
  const range = Number(m.look_range) || 22;   // svg units at viewBox 1024
  if (lookEl && !REDUCED) lookEl.style.transition = 'translate 340ms cubic-bezier(.2,.8,.2,1)';
  if (REDUCED) node.classList.add('hm-reduced');
  // Pose blend: ending or swapping a CSS animation makes a part jump (transitions do not fire for that); ease it over
  // 180 ms instead. Called just before a class change: the old transforms are read now, compared one frame later
  // (changes in the same task share one blend), and each part that moved starts from where it was.
  const parts = Array.prototype.slice.call(node.querySelectorAll('.hm-float,.hm-nodder,.hm-act,.hm-arm-l-loop,.hm-arm-r-loop,.hm-arm-l-shot,.hm-arm-r-shot,.hm-look,.hm-key-shot,.hm-ring,.hm-shadow-shot'));
  const nums = (t) => (t && t !== 'none' ? t.slice(t.indexOf('(') + 1, -1).split(',').map(Number) : [1, 0, 0, 1, 0, 0]);
  const far = (a, b) => {
    const p = nums(a); const q = nums(b);
    return Math.abs(p[4] - q[4]) > 2 || Math.abs(p[5] - q[5]) > 2 || [0, 1, 2, 3].some((i) => Math.abs(p[i] - q[i]) > 0.01);
  };
  let before = null;
  function blend() {
    if (before || REDUCED || !node.animate || !parts.length) return;
    before = parts.map((el) => getComputedStyle(el).transform);
    requestAnimationFrame(() => {
      const was = before;
      before = null;
      parts.forEach((el, i) => {
        if (far(was[i], getComputedStyle(el).transform)) el.animate([{ offset: 0, transform: was[i] }], { duration: 180, easing: 'cubic-bezier(.3,0,.3,1)' });
      });
    });
  }
  return {
    aspect: Array.isArray(m.canvas) && m.canvas[1] ? m.canvas[0] / m.canvas[1] : 1,
    loops, oneshots,
    showLoop(name) {
      if (name === loop) return;
      blend();
      if (loop) node.classList.remove('hm-state-' + loop);
      loop = name;
      node.classList.add('hm-state-' + name);
    },
    // resolves true when the one-shot ran to its end, false when another one ended it first
    oneshot(name) {
      const cls = 'hm-play-' + name;
      const on = node.classList.contains(cls);
      // a nod still playing is not restarted (keypad taps come faster than its 450 ms)
      if (on && name === 'nod' && runs.nod) return runs.nod.done;
      blend();
      // one gesture at a time: a new one-shot ends the others (the nod has its own wrapper in the rig and may overlap)
      if (name !== 'nod') {
        Array.prototype.slice.call(node.classList).forEach((c) => {
          if (c.indexOf('hm-play-') === 0 && c !== cls && c !== 'hm-play-nod') { node.classList.remove(c); runs[c.slice(8)] = null; }
        });
      }
      // a reflow restarts the same one-shot; between two different ones it would show the bare state for a frame
      if (on) { node.classList.remove(cls); void node.getBoundingClientRect(); }
      node.classList.add(cls);
      const my = {};
      runs[name] = my;
      my.done = sleep(Number(ms[name]) || 900).then(() => {
        if (runs[name] !== my) return false;
        blend();
        node.classList.remove(cls);
        runs[name] = null;
        return true;
      });
      return my.done;
    },
    speaking(on) { node.classList.toggle('hm-speaking', !!on); },
    look(x, y) { if (lookEl) lookEl.style.translate = (x * range).toFixed(1) + 'px ' + (y * range).toFixed(1) + 'px'; },
    night(on) { node.classList.toggle('hm-night', !!on); },
    placement(p) {
      ['hero', 'companion', 'outcome'].forEach((n) => node.classList.toggle('hm-place-' + n, n === p));
    },
    destroy() { root.remove(); },
  };
}

// One file per state: svg (inlined), lottie, frames or video. Every state gets its own stacked layer.
async function perState(host, m) {
  const states = m.states || {};
  const names = Object.keys(states);
  if (!names.length) throw new Error('no states');
  const root = layer(host);
  const layers = {};
  const loops = new Set();
  const oneshots = new Set();
  let lottie = null;
  if (m.format === 'lottie') lottie = await loadLottie();
  const frameTimers = {};
  for (const name of names) {
    const st = typeof states[name] === 'string' ? { src: states[name] } : (states[name] || {});
    (st.loop === false ? oneshots : loops).add(name);
    const el = layer(root);
    el.style.display = 'none';
    if (m.format === 'svg') {
      el.appendChild(parseSvg(await fetchText(BASE + st.src)));
    } else if (m.format === 'lottie') {
      el._anim = lottie.loadAnimation({ container: el, renderer: 'svg', loop: st.loop !== false, autoplay: false, path: BASE + st.src });
    } else if (m.format === 'frames') {
      const img = document.createElement('img');
      img.alt = '';
      img.style.cssText = 'width:100%;height:100%;object-fit:contain;object-position:50% 100%;display:block';
      const srcs = (Array.isArray(st.src) ? st.src : [st.src]).map((s) => BASE + s);
      srcs.forEach((s) => { const pre = new Image(); pre.src = s; });
      img.src = srcs[0];
      el.appendChild(img);
      el._frames = { img, srcs, fps: Number(st.fps || m.fps) || 24, loop: st.loop !== false };
    } else if (m.format === 'video') {
      const v = document.createElement('video');
      v.muted = true; v.playsInline = true; v.loop = st.loop !== false; v.preload = 'auto';
      v.setAttribute('muted', ''); v.setAttribute('playsinline', '');
      v.src = BASE + st.src;
      v.style.cssText = 'width:100%;height:100%;object-fit:contain;object-position:50% 100%;display:block';
      el.appendChild(v);
      el._video = v;
    }
    layers[name] = el;
  }
  let shown = null;
  function start(name) {
    const el = layers[name];
    if (!el) return 0;
    el.style.display = 'block';
    if (el._anim) { el._anim.goToAndPlay(0, true); return el._anim.getDuration ? el._anim.getDuration(false) * 1000 : 1200; }
    if (el._video) { try { el._video.currentTime = 0; el._video.play().catch(() => {}); } catch (e) { /* ignore */ } return (el._video.duration || 1.2) * 1000; }
    if (el._frames) {
      const f = el._frames;
      clearInterval(frameTimers[name]);
      let i = 0;
      f.img.src = f.srcs[0];
      if (!REDUCED) frameTimers[name] = setInterval(() => {
        i += 1;
        if (i >= f.srcs.length) { if (!f.loop) { clearInterval(frameTimers[name]); return; } i = 0; }
        f.img.src = f.srcs[i];
      }, 1000 / f.fps);
      return f.srcs.length * 1000 / f.fps;
    }
    return 0;
  }
  function stop(name) {
    const el = layers[name];
    if (!el) return;
    el.style.display = 'none';
    if (el._anim) el._anim.stop();
    if (el._video) el._video.pause();
    clearInterval(frameTimers[name]);
  }
  let loopName = null;
  let speakingOn = false;
  const ms = m.oneshot_ms || {};
  return {
    aspect: Array.isArray(m.canvas) && m.canvas[1] ? m.canvas[0] / m.canvas[1] : 1,
    loops, oneshots,
    showLoop(name) {
      loopName = name;
      const want = speakingOn && layers.talk ? 'talk' : name;
      if (shown === want) return;
      if (shown) stop(shown);
      shown = want;
      start(want);
    },
    oneshot(name) {
      if (shown) stop(shown);
      shown = name;
      const d = start(name);
      return sleep(Number(ms[name]) || d || 1200).then(() => { if (shown === name) { stop(name); shown = null; this.showLoop(loopName || 'idle'); } });
    },
    speaking(on) { speakingOn = !!on; if (loopName) this.showLoop(loopName); },
    look() {},
    night(on) { root.classList.toggle('hm-night', !!on); },
    placement() {},
    destroy() { Object.keys(frameTimers).forEach((k) => clearInterval(frameTimers[k])); root.remove(); },
  };
}

function loadLottie() {
  if (window.lottie) return Promise.resolve(window.lottie);
  return new Promise((resolve, reject) => {
    const s = document.createElement('script');
    s.src = '/static/shared/vendor/lottie_light.min.js';
    s.onload = () => (window.lottie ? resolve(window.lottie) : reject(new Error('lottie missing')));
    s.onerror = () => reject(new Error('lottie not vendored'));
    document.head.appendChild(s);
    setTimeout(() => reject(new Error('lottie timeout')), 4000);
  });
}

// ------------------------------------------------------------------------------------------------ placeholder
// The hotel's key card with two pill eyes. Layers: hop (one-shots) > card > look (gaze) > glance (idle loop) >
// pose (state, with a transition) > eye (blink loop). Colours come from the page: --k-card, --k-card-ink, --k-card-edge.
const PH_CSS = `
.hm-ph{position:absolute;left:0;top:0;width:100%;height:100%}
.hm-ph-hop,.hm-ph-card,.hm-ph-look,.hm-ph-glance,.hm-ph-pose{position:absolute;left:0;top:0;width:100%;height:100%}
.hm-ph-card{border-radius:5.8%/3.66%;background:var(--k-card,#151313);color:var(--k-card-ink,#fff);box-shadow:inset 0 0 0 1px var(--k-card-edge,rgba(0,0,0,0));overflow:hidden}
.hm-ph-look{transition:transform 340ms cubic-bezier(.2,.8,.2,1);transform:translate(calc(var(--lx,0) * 9%),calc(var(--ly,0) * 6%))}
.hm-ph-pose{display:flex;justify-content:center;align-items:center;gap:20%;padding-bottom:12%;box-sizing:border-box;transition:transform 320ms cubic-bezier(.16,1,.3,1)}
.hm-ph-eye{display:block;width:13%;height:21%;border-radius:999px;background:currentColor;animation:hm-blink 5.2s ease-in-out infinite}
.hm-ph-eye+.hm-ph-eye{animation-delay:.04s}
.hm-ph-glance{animation:hm-glance 9s ease-in-out infinite}
.hm-ph-mouth{position:absolute;left:39%;width:22%;top:63%;height:3%;border-radius:999px;background:currentColor;opacity:0;transition:opacity 160ms}
.hm-ph-z{position:absolute;right:16%;top:14%;width:13%;height:13%;opacity:0}
.hm-ph-z svg{display:block;width:100%;height:100%;fill:none;stroke:currentColor;stroke-width:1.7;stroke-linecap:square;stroke-linejoin:miter}
.hm-ph-z+.hm-ph-z{right:28%;top:24%;width:9%;height:9%}
.hm-ph-z+.hm-ph-z+.hm-ph-z{right:9%;top:5%;width:11%;height:11%}
.hm-ph[data-s="listen"] .hm-ph-pose,.hm-ph[data-s="talk"] .hm-ph-pose{transform:translateX(9%)}
.hm-ph[data-s="listen"] .hm-ph-glance,.hm-ph[data-s="talk"] .hm-ph-glance,.hm-ph[data-s="think"] .hm-ph-glance,
.hm-ph[data-s="work"] .hm-ph-glance,.hm-ph[data-s="happy"] .hm-ph-glance,.hm-ph[data-s="reassure"] .hm-ph-glance,
.hm-ph[data-s="sleep"] .hm-ph-glance{animation:none}
.hm-ph[data-s="think"] .hm-ph-pose{transform:translate(6%,-10%)}
.hm-ph[data-s="think"] .hm-ph-eye,.hm-ph[data-s="reassure"] .hm-ph-eye{animation:hm-blink-slow 6.5s ease-in-out infinite}
.hm-ph[data-s="work"] .hm-ph-pose{transform:translateY(9%) scaleY(.86)}
.hm-ph[data-s="happy"] .hm-ph-pose{transform:translateY(-6%) scaleY(.45)}
.hm-ph[data-s="happy"] .hm-ph-eye{animation:none}
.hm-ph[data-s="reassure"] .hm-ph-pose{transform:translateY(4%) scaleY(.8)}
.hm-ph[data-s="sleep"] .hm-ph-pose{transform:translateY(5%) scaleY(.09)}
.hm-ph[data-s="sleep"] .hm-ph-eye{animation:none}
.hm-ph[data-s="sleep"] .hm-ph-card{animation:hm-breathe 4.6s ease-in-out infinite}
.hm-ph[data-s="sleep"] .hm-ph-z{animation:hm-z 3.6s ease-in-out infinite}
.hm-ph[data-s="sleep"] .hm-ph-z+.hm-ph-z{animation-delay:1.2s}
.hm-ph[data-s="sleep"] .hm-ph-z+.hm-ph-z+.hm-ph-z{animation-delay:2.4s}
.hm-ph.is-speaking .hm-ph-mouth{opacity:1;animation:hm-talk 300ms ease-in-out infinite alternate}
@keyframes hm-blink{0%,90%,100%{transform:scaleY(1)}93%{transform:scaleY(.08)}96%{transform:scaleY(1)}}
@keyframes hm-blink-slow{0%,84%,100%{transform:scaleY(1)}90%{transform:scaleY(.1)}95%{transform:scaleY(1)}}
@keyframes hm-glance{0%,26%{transform:translate(0,0)}32%,50%{transform:translate(6%,-1%)}56%,72%{transform:translate(-5%,0)}78%,100%{transform:translate(0,0)}}
@keyframes hm-breathe{0%,100%{transform:scale(1)}50%{transform:scale(1.018)}}
@keyframes hm-z{0%{opacity:0;transform:translateY(30%)}30%{opacity:1}80%{opacity:0;transform:translateY(-60%)}100%{opacity:0;transform:translateY(-60%)}}
@keyframes hm-talk{0%{transform:scale(.7,.5)}100%{transform:scale(1,1.6)}}
@media (prefers-reduced-motion: reduce){.hm-ph *{animation:none!important;transition:none!important}}
`;

function placeholder(host) {
  if (!document.getElementById('hm-ph-style')) {
    const st = document.createElement('style');
    st.id = 'hm-ph-style';
    st.textContent = PH_CSS;
    document.head.appendChild(st);
  }
  const root = document.createElement('div');
  root.className = 'hm-ph';
  root.dataset.s = 'idle';
  const zsvg = '<svg viewBox="0 0 10 10" aria-hidden="true"><path d="M2 2.2H8L2 7.8H8"/></svg>';
  root.innerHTML = '<div class="hm-ph-hop"><div class="hm-ph-card"><div class="hm-ph-look"><div class="hm-ph-glance"><div class="hm-ph-pose">'
    + '<i class="hm-ph-eye"></i><i class="hm-ph-eye"></i></div></div></div><i class="hm-ph-mouth"></i>'
    + '<i class="hm-ph-z">' + zsvg + '</i><i class="hm-ph-z">' + zsvg + '</i><i class="hm-ph-z">' + zsvg + '</i></div></div>';
  host.appendChild(root);
  const hop = root.querySelector('.hm-ph-hop');
  const look = root.querySelector('.hm-ph-look');
  const pose = root.querySelector('.hm-ph-pose');
  const eyes = Array.prototype.slice.call(root.querySelectorAll('.hm-ph-eye'));
  const anim = (el, frames, opts) => (REDUCED ? Promise.resolve() : el.animate(frames, opts).finished.catch(() => {}));
  const ONESHOT = {
    nod: () => anim(hop, [{ transform: 'translateY(0)' }, { transform: 'translateY(4%)' }, { transform: 'translateY(0)' }], { duration: 300, easing: 'cubic-bezier(.3,.7,.3,1)' }),
    greet: () => Promise.all([
      anim(hop, [{ transform: 'translateY(0)' }, { transform: 'translateY(-5%)' }, { transform: 'translateY(0)' }], { duration: 420, easing: 'cubic-bezier(.3,1.4,.5,1)' }),
      Promise.all(eyes.map((e) => anim(e, [{ transform: 'scaleY(1)' }, { transform: 'scaleY(.45)' }, { transform: 'scaleY(1)' }], { duration: 420, easing: 'ease-in-out' }))),
    ]),
    wink: () => anim(eyes[1], [{ transform: 'scaleY(1)' }, { transform: 'scaleY(.1)', offset: 0.4 }, { transform: 'scaleY(.1)', offset: 0.6 }, { transform: 'scaleY(1)' }], { duration: 520, easing: 'ease-in-out' }),
    surprised: () => anim(pose, [{ transform: 'scale(1)' }, { transform: 'scale(1.2)', offset: 0.3 }, { transform: 'scale(1)' }], { duration: 600, easing: 'cubic-bezier(.3,1.4,.5,1)' }),
    confused: () => anim(look, [{ transform: 'rotate(0deg)' }, { transform: 'rotate(-7deg) translateY(-3%)', offset: 0.3 }, { transform: 'rotate(-7deg) translateY(-3%)', offset: 0.75 }, { transform: 'rotate(0deg)' }], { duration: 900, easing: 'ease-in-out' }),
    point: () => anim(look, [{ transform: 'translate(0,0)' }, { transform: 'translate(-8%,12%)', offset: 0.25 }, { transform: 'translate(-8%,12%)', offset: 0.8 }, { transform: 'translate(0,0)' }], { duration: 1100, easing: 'ease-in-out' }),
  };
  return {
    aspect: 1 / 1.585,
    loops: new Set(['idle', 'listen', 'talk', 'think', 'work', 'happy', 'reassure', 'sleep']),
    oneshots: new Set(Object.keys(ONESHOT)),
    showLoop(name) {
      const was = root.dataset.s;
      root.dataset.s = name;
      if (name === 'happy' && was !== 'happy') anim(hop, [{ transform: 'translateY(0)' }, { transform: 'translateY(-4%)' }, { transform: 'translateY(0)' }], { duration: 300, easing: 'cubic-bezier(.3,1.4,.5,1)' });
    },
    oneshot(name) { return (ONESHOT[name] || (() => Promise.resolve()))(); },
    speaking(on) { root.classList.toggle('is-speaking', !!on); },
    look(x, y) { look.style.setProperty('--lx', x.toFixed(3)); look.style.setProperty('--ly', y.toFixed(3)); },
    night() {},
    placement() {},
    destroy() { root.remove(); },
  };
}

// ------------------------------------------------------------------------------------------------ mount
export async function mountCharacter(host, opts = {}) {
  let manifest = null;
  let impl = null;
  if (!opts.placeholder) {
    try { manifest = JSON.parse(await fetchText(BASE + 'character.json', 3000)); } catch (e) { manifest = null; }
  }
  if (manifest) {
    try {
      if (manifest.format === 'svg-rig') impl = await svgRig(host, manifest);
      else if (['svg', 'lottie', 'frames', 'video'].indexOf(manifest.format) >= 0) impl = await perState(host, manifest);
    } catch (e) {
      console.warn('Hemy character: falling back to the placeholder', e);
      host.textContent = '';
      impl = null;
    }
  }
  if (!impl) { manifest = null; impl = placeholder(host); }
  const fallbacks = Object.assign({}, DEFAULT_FALLBACKS, (manifest && manifest.fallbacks) || {});
  const thenMap = Object.assign({}, DEFAULT_THEN, (manifest && manifest.then) || {});
  if (manifest && manifest.plate) host.dataset.plate = manifest.plate;
  host.style.transformOrigin = '0 0';

  const known = (n) => impl.loops.has(n) || impl.oneshots.has(n);
  function resolve(name) {
    let n = name;
    for (let i = 0; i < 4 && n && !known(n); i++) n = fallbacks[n];
    return n && known(n) ? n : (impl.loops.has('idle') ? 'idle' : Array.from(impl.loops)[0]);
  }

  let loop = 'idle';
  let token = 0;
  let chainEnd = null;   // the loop that the running one-shot chain ends in (wake -> greet -> listen)
  let owed = null;       // that loop, when it was asked for while the chain still played
  let flight = null;
  function endOf(name) {
    let n = name;
    for (let i = 0; i < 8 && n; i++) {
      const r = resolve(n);
      if (impl.loops.has(r)) return r;
      let next = thenMap[n];
      if (!next || resolve(next) === r) next = thenMap[r];
      n = next;
    }
    return null;
  }
  function go(name, inChain) {
    const r = resolve(name);
    // asking for the loop that the running chain ends in anyway must not cut the chain short (at night the home
    // screen asks for listen while wake and greet still play); the chain lands there, so the ask is only noted
    if (!inChain && chainEnd && impl.loops.has(r) && r === chainEnd) { owed = r; return Promise.resolve(); }
    const my = ++token;
    if (impl.loops.has(r)) { chainEnd = null; owed = null; loop = r; impl.showLoop(r); return Promise.resolve(); }
    if (!inChain) chainEnd = endOf(name);
    // what follows the one-shot: the asked name's chain, unless it only leads to the one-shot already playing
    // (wake falls back to greet, and wake -> greet would play greet twice)
    let next = thenMap[name];
    if (!next || resolve(next) === r) next = thenMap[r];
    return impl.oneshot(r).then((ran) => {
      if (my !== token) return undefined;   // a newer setState took over
      if (next && ran !== false) return go(next, true);
      // the chain is over, or another one-shot cut it: land in the loop it was heading for, or the one asked for meanwhile
      const land = (ran === false && chainEnd) || owed;
      chainEnd = null;
      owed = null;
      if (land && land !== loop) { loop = land; impl.showLoop(land); }
      return undefined;
    });
  }
  const api = {
    format: manifest ? manifest.format : 'placeholder',
    name: (manifest && manifest.name) || 'Hemy',
    aspect: impl.aspect || 1,
    get state() { return loop; },
    setState(name) { return go(name, false); },
    play(name) {
      const r = resolve(name);
      if (impl.oneshots.has(r)) return impl.oneshot(r);
      if (impl.loops.has(r) && r !== loop) {   // a loop used as a one-shot: show it briefly, then back
        const back = loop; const my = token;
        impl.showLoop(r);
        return sleep(1200).then(() => { if (my === token) impl.showLoop(back); });
      }
      return Promise.resolve();
    },
    setSpeaking(on) { impl.speaking(on); },
    lookAt(x, y) {
      const c = (v) => Math.max(-1, Math.min(1, Number(v) || 0));
      impl.look(c(x), c(y));
    },
    setNight(on) { impl.night(on); },
    setPlacement(name, rect, animate = true) {
      host.dataset.placement = name;
      impl.placement(name);
      if (!rect) return;
      const old = host.getBoundingClientRect();
      if (flight) { try { flight.cancel(); } catch (e) { /* ignore */ } flight = null; }
      host.style.left = rect.left + 'px';
      host.style.top = rect.top + 'px';
      host.style.width = rect.width + 'px';
      host.style.height = rect.height + 'px';
      if (animate && !REDUCED && old.width > 0 && rect.width > 0 && host.style.opacity !== '0') {
        const s = old.width / rect.width;
        const dx = old.left - rect.left;
        const dy = old.top - rect.top;
        if (Math.abs(dx) > 1 || Math.abs(dy) > 1 || Math.abs(s - 1) > 0.01) {
          flight = host.animate([{ transform: `translate(${dx}px, ${dy}px) scale(${s})` }, { transform: 'none' }],
            { duration: FLIGHT_MS, easing: FLIGHT_EASE });
        }
      }
    },
    setVisible(on) { host.style.opacity = on ? '' : '0'; },
    destroy() { impl.destroy(); },
  };
  api.setState(opts.state || 'idle');
  if (opts.placement) api.setPlacement(opts.placement);
  return api;
}
