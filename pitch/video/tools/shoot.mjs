// Record the clips of the demo video with Playwright (Chromium, 1920x1080, video recording on).
//
//   node pitch/video/tools/shoot.mjs --base http://127.0.0.1:8092/ --work DIR --state DIR [--only lena,how] [--cards-only 1]
//
// One clip per unique "clip" name in scenes.json. Cards are pages in pitch/video/web/ with Hemy's real character,
// served from disk on a page origin of their own (http://film.local/: /static/* from src/web, /video/* from
// pitch/video/web and WORK), so cards need no server; their timeline (the character's states and the speaking windows
// of the spoken words) comes from scenes.json and WORK/plan.json. Robot-screen clips drive the real kiosk (and the
// door mock and the staff page) of the server at --base, inside pitch/video/web/frame.html, which the browser loads
// from the same origin (a Playwright route serves /video/* from disk; nothing is written to the server).
// Every clip logs the character's class changes (meta.anim: [{t, on, where}], clip seconds), the card's and the
// kiosk's own, so tools/check.py can tell which of the 19 animations were on screen, from the recording itself.
// In live mode the server's 'porter' events (GET /api/stream) put a small "Apertus ..." mark on the frame while
// Apertus does a job (picks or words a question, maps spoken words, screens them); meta.apertus lists them.
// Each clip writes WORK/clips/<clip>.webm and <clip>.json {ok, marks: {sceneId: seconds}, end, variant, notes}.
// A clip that throws writes ok:false and the run goes on; tools/assemble.py then uses the last good clip.
// The server must run on scratch data and state: the clips check a guest in, log her evening and reset counters.
import { createRequire } from 'module';
import { spawnSync } from 'child_process';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const PW_DIR = process.env.PLAYWRIGHT_DIR || '/home/user/.local/share/mise/installs/playwright/1.65.1/node_modules/';
const require = createRequire(PW_DIR);
const { chromium } = require('playwright');

const HERE = path.dirname(fileURLToPath(import.meta.url));
const VIDEO = path.resolve(HERE, '..');
const HEMY = path.resolve(VIDEO, '..', '..');
const args = Object.fromEntries(process.argv.slice(2).reduce((a, x, i, l) => (x.startsWith('--') ? a.concat([[x.slice(2), l[i + 1] && !l[i + 1].startsWith('--') ? l[i + 1] : '1']]) : a), []));
const BASE = (args.base || 'http://127.0.0.1:8092/').replace(/\/?$/, '/');
const WORK = args.work;
const STATE = args.state || '';
const ONLY = args.only ? args.only.split(',') : null;
const CARD_BASE = 'http://film.local/';
const SRC_WEB = path.join(args.src || path.join(HEMY, 'src'), 'web');
const PY = path.join(HEMY, '.venv/bin/python');
if (!WORK) { console.error('shoot: --work is required'); process.exit(2); }
if (/:(8000|8080|8200)\/$/.test(BASE)) { console.error('shoot: refusing a reserved port; use your own trial server'); process.exit(2); }
const PLAN = (() => { try { return JSON.parse(fs.readFileSync(path.join(WORK, 'plan.json'), 'utf8')); } catch (e) { return { scenes: {} }; } })();
fs.mkdirSync(path.join(WORK, 'clips'), { recursive: true });

const SC = JSON.parse(fs.readFileSync(path.join(VIDEO, 'scenes.json'), 'utf8'));
const clipsInOrder = [...new Set(SC.scenes.map((s) => s.clip))];
const scenesOf = (clip) => SC.scenes.filter((s) => s.clip === clip);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// ------------------------------------------------------------------ HTTP (staff routes: the trial runs with HEMY_STAFF_TOKEN=off)
async function api(method, p, body) {
  const r = await fetch(BASE.replace(/\/$/, '') + p, { method, headers: { 'content-type': 'application/json' }, body: body ? JSON.stringify(body) : undefined });
  const t = await r.text();
  try { return Object.assign(JSON.parse(t), { _status: r.status }); } catch (e) { return { _status: r.status, _text: t.slice(0, 200) }; }
}
const post = (p, b) => api('POST', p, b || {});
const get = (p) => api('GET', p);

// the true option of the current question, from the scratch state db (the recorder only; the kiosk never sees it)
function truth(sid) {
  if (!STATE) return null;
  const code = `import sqlite3, json, sys
db = sqlite3.connect(sys.argv[1])
row = db.execute("select state from sessions where sid=?", (sys.argv[2],)).fetchone()
cur = (json.loads(row[0]) if row else {}).get('current') or {}
print(json.dumps({"true_ids": cur.get("true_ids") or []}))`;
  const r = spawnSync(PY, ['-c', code, path.join(STATE, 'hemy.sqlite'), sid], { encoding: 'utf8' });
  if (r.status !== 0) return null;
  try { return JSON.parse(r.stdout).true_ids; } catch (e) { return null; }
}

// ------------------------------------------------------------------ a recorded page
let CURRENT = null;
let HEALTH_MODE = '';   // the open recording, closed by the runner when a clip throws
async function openPage(browser, clip, opts) {
  const dir = path.join(WORK, 'raw', clip);
  fs.rmSync(dir, { recursive: true, force: true });
  fs.mkdirSync(dir, { recursive: true });
  const ctx = await browser.newContext({
    viewport: { width: SC.width, height: SC.height },
    recordVideo: { dir, size: { width: SC.width, height: SC.height } },
    permissions: ['microphone'],
  });
  const serveVideo = async (route) => {
    const u = new URL(route.request().url());
    const rel = decodeURIComponent(u.pathname.replace(/^\/video\//, ''));
    let f = (rel === 'numbers.json' || rel === 'run.json' || rel.startsWith('voice/')) ? path.join(WORK, rel) : path.join(VIDEO, 'web', rel);
    if (!f.startsWith(VIDEO) && !f.startsWith(WORK)) return route.fulfill({ status: 403 });
    if (!fs.existsSync(f)) return route.fulfill({ status: 404, body: 'not found' });
    return route.fulfill({ path: f, headers: { 'cache-control': 'no-cache' } });
  };
  await ctx.route(BASE + 'video/**', serveVideo);
  // the cards' own origin: everything from disk, no server
  await ctx.route(CARD_BASE + '**', async (route) => {
    const u = new URL(route.request().url());
    if (u.pathname.startsWith('/video/')) return serveVideo(route);
    if (u.pathname.startsWith('/static/')) {
      const f = path.join(SRC_WEB, decodeURIComponent(u.pathname.replace(/^\/static\//, '')));
      if (!f.startsWith(SRC_WEB) || !fs.existsSync(f)) return route.fulfill({ status: 404, body: 'not found' });
      return route.fulfill({ path: f, headers: { 'cache-control': 'no-cache' } });
    }
    return route.fulfill({ status: 404, body: 'not found' });
  });
  // the guest's voice: getUserMedia answers with the wav named in window.__videoUtter (synthesised on this machine);
  // without it, Chromium's fake microphone (--use-fake-device-for-media-stream) answers as usual
  await ctx.addInitScript(MIC_SHIM);
  const page = await ctx.newPage();
  const t0 = Date.now();
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  CURRENT = { ctx, page, t0, dir, errors, marks: {}, notes: [], at: () => (Date.now() - t0) / 1000 };
  return CURRENT;
}
async function animLog(rec) {
  // the character's class changes, from the card page and from the kiosk inside the frame (clip seconds)
  const out = [];
  const grab = async (fr, where) => {
    try { for (const a of (await fr.evaluate(() => window.__anim || [])) || []) out.push({ t: Math.round((a.t - rec.t0) / 10) / 100, on: a.on, where: a.where || where }); } catch (e) { /* gone */ }
  };
  await grab(rec.page.mainFrame(), 'card');
  for (const fr of rec.page.frames()) if (fr !== rec.page.mainFrame()) await grab(fr, 'kiosk');
  return out.sort((a, b) => a.t - b.t);
}
async function closePage(rec, clip, extra) {
  const end = rec.at();
  rec.anim = await animLog(rec);
  if (rec.stream) { try { rec.stream.abort(); } catch (e) { /* closed */ } }
  const video = rec.page.video();
  await rec.ctx.close();
  const src = await video.path();
  const dst = path.join(WORK, 'clips', clip + '.webm');
  fs.copyFileSync(src, dst);
  const meta = Object.assign({ ok: true, clip, marks: rec.marks, end, notes: rec.notes, errors: rec.errors, shot_at: new Date().toISOString(),
    anim: rec.anim || [], apertus: rec.apertus || [] }, extra || {});
  fs.writeFileSync(path.join(WORK, 'clips', clip + '.json'), JSON.stringify(meta, null, 1));
  return meta;
}

const MIC_SHIM = `(() => {
  const md = navigator.mediaDevices;
  if (!md || !md.getUserMedia) return;
  const orig = md.getUserMedia.bind(md);
  md.getUserMedia = async (c) => {
    const url = window.__videoUtter;
    if (!c || !c.audio || !url) return orig(c);
    const ctx = new AudioContext();
    const buf = await ctx.decodeAudioData(await (await fetch(url)).arrayBuffer());
    const dest = ctx.createMediaStreamDestination();
    const src = ctx.createBufferSource();
    src.buffer = buf; src.connect(dest);
    setTimeout(() => { try { src.start(); window.__videoUtterAt = Date.now(); } catch (e) {} }, 300);
    for (const t of dest.stream.getAudioTracks()) { const stop = t.stop.bind(t); t.stop = () => { stop(); ctx.close(); }; }
    return dest.stream;
  };
})();`;

// a spoken line of a guest: ElevenLabs (tools/eleven.py, cached; the film's voices only, never the product) when the
// key file is there and the film uses it (run.json engine "eleven"), else Piper on this machine; returns the served path
const PIPER = path.join(process.env.HOME, 'models/hemy-voice/piper-venv/bin/piper');
const GUEST_VOICE = path.join(process.env.HOME, 'models/hemy-voice/piper/en_GB-cori-medium.onnx');
const RUN = (() => { try { return JSON.parse(fs.readFileSync(path.join(WORK, 'run.json'), 'utf8')); } catch (e) { return {}; } })();
let utterN = 0;
function utter(text, who) {
  fs.mkdirSync(path.join(WORK, 'voice'), { recursive: true });
  const name = `u${++utterN}.wav`;
  const out = path.join(WORK, 'voice', name);
  let voice = 'Piper en_GB-cori-medium';
  if (RUN.engine === 'eleven') {
    const code = `import json, sys
sys.path.insert(0, ${JSON.stringify(HERE)})
import eleven
v = eleven.Voices(overrides=json.loads(sys.argv[4]))
r = v.say(sys.argv[1], sys.argv[2], sys.argv[3])
print(json.dumps({"dur": r["dur"], "voice": v.describe(sys.argv[1])}))`;
    const r = spawnSync(PY, ['-I', '-c', code, who || 'lena', text, out, JSON.stringify(RUN.voices || {})], { encoding: 'utf8' });
    if (r.status !== 0) throw new Error('the guest line could not be made with ElevenLabs: ' + (r.stderr || '').slice(-200));
    try { voice = JSON.parse(r.stdout.trim().split('\n').pop()).voice; } catch (e) { voice = 'ElevenLabs'; }
  } else {
    const r = spawnSync(PIPER, ['-m', GUEST_VOICE, '-f', out, '--length-scale', '1.05'], { input: text, encoding: 'utf8' });
    if (r.status !== 0) throw new Error('piper failed for the guest line: ' + (r.stderr || '').slice(-200));
  }
  utterVoice[name] = voice;
  return BASE + 'video/voice/' + name;
}
const utterVoice = {};
async function say(rec, kf, text, url) {
  await kf.evaluate((u) => { window.__videoUtter = u; window.__videoUtterAt = 0; }, url);
  const nm = path.basename(new URL(url).pathname);
  rec.pendingUtter = { wav: path.join(WORK, 'voice', nm), text, who: 'lena', voice: utterVoice[nm] || '' };
  const box = await rec.page.locator('.robot').boundingBox();
  await rec.page.evaluate(([t, x, y]) => window.V.speech('\u201c' + t + '\u201d', x, y, 'Lena says'), [text, box.x + 28, box.y + box.height - 250]);
}
// when the line was played into the microphone (clip seconds), kept in the clip's meta as utters: [{at, wav, text}]
async function heard(rec, kf) {
  const at = await kf.evaluate(() => window.__videoUtterAt || 0).catch(() => 0);
  if (at && rec.pendingUtter) (rec.utters = rec.utters || []).push(Object.assign({ at: Math.round((at - rec.t0) / 10) / 100 }, rec.pendingUtter));
  rec.pendingUtter = null;
}
const unsay = (rec) => rec.page.evaluate(() => window.V.speech(''));

// a visible tap: the ring is drawn on the frame page at the element's centre, then the real click happens
async function tap(rec, locator, opts) {
  await locator.waitFor({ state: 'visible', timeout: (opts && opts.timeout) || 20000 });
  const b = await locator.boundingBox();
  if (b) await rec.page.evaluate(([x, y]) => window.V.tap(x, y), [b.x + b.width / 2, b.y + b.height / 2]);
  await sleep(140);
  await locator.click();
}
async function waitUntil(rec, tSec) { const ms = (tSec - rec.at()) * 1000; if (ms > 0) await sleep(ms); }

// ------------------------------------------------------------------ cards
function cardTimeline(scene) {
  const rows = ((PLAN.scenes || {})[scene.id] || {}).main || [];
  const speak = [];
  for (const r of rows) for (const w of r.speak || []) speak.push(w);
  return { hemy: scene.hemy || [], speak };
}
async function card(browser, clip, file) {
  const [scene] = scenesOf(clip);
  const rec = await openPage(browser, clip);
  await rec.page.goto(CARD_BASE + 'video/' + (scene.page || file), { waitUntil: 'load' });
  await rec.page.evaluate(() => window.V.ready());
  await sleep(500);
  rec.marks[scene.id] = rec.at();
  await rec.page.evaluate((tl) => window.V.start(tl), cardTimeline(scene));
  await sleep(scene.len * 1000 + 400);
  return closePage(rec, clip);
}

// ------------------------------------------------------------------ the robot screen
async function kioskFrame(rec, query, side) {
  await rec.page.goto(BASE + 'video/frame.html', { waitUntil: 'load' });
  if (side) await rec.page.evaluate(([u, l]) => window.V.side(u, l), [side.url, side.label]);
  await rec.page.evaluate((u) => { document.getElementById('kiosk').src = u; }, BASE + '?' + new URLSearchParams(Object.assign({ noidle: '1' }, query)));
  const kf = await (await rec.page.$('#kiosk')).contentFrame();
  await kf.waitForSelector('[data-screen="attract"]', { timeout: 20000 });
  await rec.page.evaluate(() => document.fonts.ready);
  if (HEALTH_MODE === 'replay') await rec.page.evaluate(() => window.V.badge('Filmed in replay mode: no model is called; code words the questions and matches spoken words'));
  await watchKiosk(kf);
  if (HEALTH_MODE === 'live') listenApertus(rec);
  return kf;
}
// the kiosk's own character: every class change of its rig, with Date.now() (kept in the kiosk's window.__anim)
async function watchKiosk(kf) {
  await kf.waitForFunction(() => document.querySelector('#hemy svg'), null, { timeout: 15000 }).catch(() => {});
  await kf.evaluate(() => {
    window.__anim = window.__anim || [];
    const svg = document.querySelector('#hemy svg');
    if (!svg) return;
    let last = '';
    const log = () => { const s = Array.prototype.filter.call(svg.classList, (c) => /^hm-(state|play)-|^hm-speaking$/.test(c)); const k = s.join(' ');
      if (k !== last) { last = k; window.__anim.push({ t: Date.now(), on: s, where: 'kiosk' }); } };
    new MutationObserver(log).observe(svg, { attributes: true, attributeFilter: ['class'] });
    log();
  }).catch(() => {});
}
// live mode: the server's 'porter' events say when Apertus did a job; the frame shows a small mark for it
const APERTUS_JOB = { choose: 'picks the next question from the stay', phrase: 'words this question', label: 'maps the answer to an option',
  screen: 'screens what was said', say: 'words this message' };   // the porter's jobs (src/hemy/porter.py); neutral: the stranger too
function listenApertus(rec) {
  const ctl = new AbortController();
  rec.stream = ctl;
  rec.apertus = rec.apertus || [];
  (async () => {
    try {
      const r = await fetch(BASE + 'api/stream', { signal: ctl.signal, headers: { accept: 'text/event-stream' } });
      const rd = r.body.getReader();
      const dec = new TextDecoder();
      let buf = '';
      for (;;) {
        const { value, done } = await rd.read();
        if (done) break;
        buf += dec.decode(value, { stream: true }).replace(/\r\n?/g, '\n');   // sse-starlette ends lines with CRLF
        let i;
        while ((i = buf.indexOf('\n\n')) >= 0) {
          const block = buf.slice(0, i); buf = buf.slice(i + 2);
          const ev = (/^event: *(.*)$/m.exec(block) || [])[1];
          const data = (/^data: *(.*)$/m.exec(block) || [])[1];
          if (ev !== 'porter' || !data) continue;
          let d; try { d = JSON.parse(data); } catch (e) { continue; }
          if (!d.ok || !APERTUS_JOB[d.job]) continue;
          rec.apertus.push({ t: Math.round(rec.at() * 100) / 100, job: d.job, ms: d.ms });
          rec.page.evaluate(([txt]) => window.V.apertus(txt, 2600), [APERTUS_JOB[d.job]]).catch(() => {});
        }
      }
    } catch (e) { /* the clip ended */ }
  })();
}
const kscreen = (kf, name, timeout) => kf.waitForSelector(`#stage > [data-screen="${name}"]`, { timeout: timeout || 20000 });
const kstate = (kf) => kf.evaluate(() => { const s = window.__hemy && window.__hemy.st; return s ? { screen: s.screen, busy: !!(s.lk && s.lk.busy), q: s.lk && s.lk.q ? { n: s.lk.q.n, sid: s.lk.q.sid, options: s.lk.q.options } : null } : {}; });

async function toLostKey(rec, kf, room) {
  await tap(rec, kf.locator('#stage > [data-screen="attract"]'));
  await kscreen(kf, 'home');
  await sleep(1300);
  await tap(rec, kf.locator('.tile', { hasText: 'Lost key' }).first());
  await kscreen(kf, 'lk-room');
  await sleep(900);
  for (const d of room) { await tap(rec, kf.locator('.pad .key', { hasText: new RegExp(`^${d}$`) }).first()); await sleep(260); }
  await sleep(350);
  await tap(rec, kf.locator('.pad .key.go'));
}
// waits for the next question (n > after) or an outcome screen; returns 'q' | 'lk-key' | 'lk-human'
async function nextStep(kf, after, timeout) {
  return Promise.race([
    kscreen(kf, 'lk-key', timeout).then(() => 'lk-key'),
    kscreen(kf, 'lk-human', timeout).then(() => 'lk-human'),
    kf.waitForFunction((n) => { const s = window.__hemy.st; const q = s.lk && s.lk.q; return s.screen === 'lk-question' && q && q.n > n && !s.lk.busy && document.querySelector('.qblock:not(.locked) .opt'); }, after, { timeout }).then(() => 'q'),
  ]);
}

async function setupNight() {
  const clk = await post('/api/staff/clock', { at: '01:08' });
  if (clk._status !== 200) throw new Error('staff clock refused (' + clk._status + '): the trial must run with HEMY_STAFF_TOKEN=off');
  await post('/api/staff/reset', {});
}
async function checkInLena() {
  // an invented guest: nickname and participant code are made up, the room is chosen by the server
  const ck = await post('/api/desk/checkin', { first: 'Lena', participant: 'P90', lang: 'en', adults: 1, children: 0, nights: 2, breakfast: true, room: null, together_with: null });
  const room = String(ck.room || '');
  if (!/^\d{3}$/.test(room)) throw new Error('desk check-in failed: ' + JSON.stringify(ck).slice(0, 200));
  for (const e of [{ type: 'minibar', room, item: 'Gummy bears' }, { type: 'pos', room, outlet: 'bar', items: ['Beer'] },
    { type: 'request', room, kind: 'wake_up', detail: '06:30' }, { type: 'hemy_topic', room, topic: 'breakfast' }]) {
    const r = await post('/api/desk/event', e);
    if (!r.ok) throw new Error('desk event ' + e.type + ': ' + JSON.stringify(r).slice(0, 200));
  }
  return room;
}

let LENA_ROOM = null;
async function lena(browser) {
  const clip = 'lena';
  const [s2, s3, s4] = scenesOf(clip);
  await setupNight();
  const room = await checkInLena();
  LENA_ROOM = room;
  const rec = await openPage(browser, clip);
  const kf = await kioskFrame(rec, { lang: 'en' }, { url: BASE + 'door/' + room, label: '<b>Her door</b> · mock of the card lock' });
  await sleep(600); await hideRoom(rec, room); await sleep(600);
  const T2 = rec.at(); rec.marks[s2.id] = T2;
  await sleep(700);
  await toLostKey(rec, kf, room);
  let step = await nextStep(kf, 0, 30000);
  if (step !== 'q') throw new Error('expected a first question, got ' + step);
  // the questions start on the storyboard's beat
  await waitUntil(rec, T2 + s2.len);
  const T3 = rec.at(); rec.marks[s3.id] = T3;
  const deadline = T3 + s3.len - 0.8;   // the key screen should be up by here
  let n = 0;
  while (step === 'q' && n < 8) {
    const st = await kstate(kf);
    const q = st.q;
    n = q.n;
    const est = Math.max(1, 5 - (n - 1));             // questions still to come (5 is typical)
    const left = deadline - rec.at() - est * 1.9;     // 1.9 s: server step and the screen's own animation
    const pause = Math.min(3.2, Math.max(1.1, left / est));
    await sleep(pause * 1000);
    const ids = truth(q.sid) || [];
    let idx = q.options.findIndex((o) => o.id === ids[0]);
    if (idx < 0) { idx = q.options.findIndex((o) => o.id === 'dk'); rec.notes.push(`question ${n}: true option unknown, tapped "I don't know"`); }
    await tap(rec, kf.locator('.qblock:not(.locked) .opt').nth(idx));
    step = await nextStep(kf, q.n, 30000);
  }
  rec.notes.push(`Lena: ${n} questions, outcome screen ${step}`);
  const T4 = rec.at(); rec.marks[s4.id] = T4;
  await sleep(s4.len * 1000 + 300);
  return closePage(rec, clip, { variant: 'tap', outcome: step, questions: n, room });
}

// Lena with her voice (wave 2, docs/night/WAVE2.md sections 3 and 4): "I lost my key" on the home screen's
// microphone, the room by keypad (it shows as dots), the first answers spoken and confirmed, the rest tapped.
// the door mock prints the room number; the film hides it, as the robot screen does (dots)
async function hideRoom(rec, room) {
  const sf = await (await rec.page.$('#sideFrame')).contentFrame();
  if (!sf) return;
  await sf.evaluate((r) => {
    const re = new RegExp('\\b' + r + '\\b', 'g');
    const fix = () => { const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let t; while ((t = w.nextNode())) if (t.nodeValue.includes(r)) t.nodeValue = t.nodeValue.replace(re, '\u2022\u2022\u2022'); };
    fix(); setInterval(fix, 100);
  }, room).catch(() => {});
}
async function lenaVoice(browser) {
  const clip = 'lena';
  const [s2, s3, s4] = scenesOf(clip);
  const health = await get('/api/health');
  if (health.voice_answers !== true) throw new Error('the server has no voice answers (health.voice_answers is not true)');
  const vh = await get('/api/voice/health');
  if (vh._status !== 200) throw new Error('the voice service does not answer /api/voice/health (' + vh._status + ')');
  const replay = health.mode === 'replay';
  await setupNight();
  const room = await checkInLena();
  LENA_ROOM = room;
  const rec = await openPage(browser, clip);
  rec.page.on('response', async (r) => {
    const u = r.url();
    if (!/\/api\/(voice\/listen|lostkey\/[^/]+\/spoken|assistant\/ask)/.test(u)) return;
    let body = ''; try { body = (await r.text()).replace(/\s+/g, ' ').slice(0, 160); } catch (e) { /* gone */ }
    (rec.net = rec.net || []).push(`${new URL(u).pathname.replace(/lostkey\/[^/]+\//, 'lostkey/{sid}/')} ${r.status()} ${body}`);
  });
  const kf = await kioskFrame(rec, { lang: 'en' }, { url: BASE + 'door/' + room, label: '<b>Her door</b> · mock of the card lock' });
  await sleep(600); await hideRoom(rec, room); await sleep(600);
  const T2 = rec.at(); rec.marks[s2.id] = T2;
  await sleep(500);
  await tap(rec, kf.locator('#stage > [data-screen="attract"]'));
  await kscreen(kf, 'home');
  await sleep(900);
  const mic = () => kf.locator('#stage > .screen').last().locator('button', { hasText: /Tap and speak/i }).first();
  const lostLine = utter('I lost my key.');
  await waitUntil(rec, T2 + 2.6);   // Hemy's first line of scene 2 ends at about 1.8 s
  await say(rec, kf, 'I lost my key.', lostLine);
  await tap(rec, mic(), { timeout: 8000 });
  await kscreen(kf, 'lk-room', 25000);
  await heard(rec, kf);
  await unsay(rec);
  rec.notes.push('voice: "I lost my key" started the flow');
  await sleep(900);
  for (const d of room) { await tap(rec, kf.locator('.pad .key', { hasText: new RegExp(`^${d}$`) }).first()); await sleep(240); }
  await sleep(300);
  await tap(rec, kf.locator('.pad .key.go'));
  let step = await nextStep(kf, 0, 30000);
  if (step !== 'q') throw new Error('expected a first question, got ' + step);
  await waitUntil(rec, T2 + s2.len);
  const T3 = rec.at(); rec.marks[s3.id] = T3;
  let n = 0; let spoken = 0;
  while (step === 'q' && n < 8) {
    const q = (await kstate(kf)).q;
    n = q.n;
    const ids = truth(q.sid) || [];
    const idx = q.options.findIndex((o) => o.id === ids[0]);
    const label = idx >= 0 ? q.options[idx].label : null;
    // spoken only where an English voice can say the answer plainly (no brand names, digits or brackets: Whisper
    // mishears Swiss brand names said by an English voice, tested about 01:30); the rest is tapped
    const speakable = label && /^[A-Za-z][A-Za-z ,'-]*$/.test(label) && !/^I don/i.test(label);
    if (speakable && spoken < 1 && rec.at() < T3 + 9) {
      const line = replay ? label + '.' : 'The ' + label.toLowerCase() + ', I think.';
      const lineUrl = utter(line);
      await sleep(600);
      await waitUntil(rec, T3 + 4.8);   // Hemy's first line of scene 3 ends at about 4.3 s (film; the scene may play 1.2x)
      await say(rec, kf, line, lineUrl);
      try {
        await tap(rec, mic(), { timeout: 6000 });
        const yes = kf.locator('.heard-yes').first();
        await yes.waitFor({ state: 'visible', timeout: 20000 });
        await heard(rec, kf);
        await unsay(rec);
        await sleep(900);
        await tap(rec, yes);
        spoken++;
        rec.notes.push(`question ${n}: spoken "${line}", heard and confirmed`);
        step = await nextStep(kf, q.n, 30000);
        continue;
      } catch (e) {
        await unsay(rec);
        await rec.page.screenshot({ path: path.join(WORK, `voice-fail-q${n}.png`) }).catch(() => {});
        rec.notes.push(`question ${n}: spoken answer not heard in time (${String(e).split('\n')[0].slice(0, 90)}); tapped instead`);
        if ((await kstate(kf)).q && (await kstate(kf)).q.n !== n) { step = await nextStep(kf, n, 30000); continue; }
      }
    } else {
      await sleep(700);
    }
    const ti = idx >= 0 ? idx : q.options.findIndex((o) => o.id === 'dk');
    await tap(rec, kf.locator('.qblock:not(.locked) .opt').nth(ti));
    step = await nextStep(kf, q.n, 30000);
  }
  if (!spoken) throw new Error('no answer was spoken and heard: ' + rec.notes.concat(rec.net || []).join(' | '));
  rec.notes.push(`Lena (voice): ${n} questions, ${spoken} spoken, outcome screen ${step}`);
  const T4 = rec.at(); rec.marks[s4.id] = T4;
  await sleep(s4.len * 1000 + 300);
  return closePage(rec, clip, { variant: replay ? 'voice-replay' : 'voice', outcome: step, questions: n, spoken, room, net: rec.net || [], utters: rec.utters || [] });
}

// the stranger tries another in-house guest's room of the synthetic hotel: since the night pass, a room that already
// got a key tonight goes straight to the night manager (HEMY_SECOND_KEY=human), which would show no guessing
function otherRoom() {
  const data = args.data || path.join(path.dirname(STATE), 'hotel');
  const pms = JSON.parse(fs.readFileSync(path.join(data, 'pms.json'), 'utf8'));
  const stays = (Array.isArray(pms) ? pms : pms.stays || []).filter((x) => x.status === 'in_house' && x.room && String(x.room) !== LENA_ROOM);
  stays.sort((a, b) => String(b.departure).localeCompare(String(a.departure)) || String(a.room).localeCompare(String(b.room)));
  if (!stays.length) throw new Error('no other in-house room in ' + data);
  return String(stays[0].room);
}
async function stranger(browser) {
  const clip = 'stranger';
  const [s5] = scenesOf(clip);
  if (!LENA_ROOM) await setupNight();
  const room = otherRoom();
  const rec = await openPage(browser, clip);
  const kf = await kioskFrame(rec, { lang: 'en' }, { url: BASE + 'staff', label: '<b>The night manager’s phone</b> · staff page' });
  await sleep(1200);
  const T5 = rec.at(); rec.marks[s5.id] = T5;
  await sleep(500);
  await toLostKey(rec, kf, room);
  let step = await nextStep(kf, 0, 30000);
  let n = 0;
  while (step === 'q' && n < 8) {
    const q = (await kstate(kf)).q;
    n = q.n;
    await sleep(600);
    const ids = truth(q.sid) || [];
    // a stranger guesses: never the true option, never "I don't know"
    let idx = q.options.findIndex((o) => o.id !== 'dk' && !ids.includes(o.id));
    if (idx < 0) idx = 0;
    await tap(rec, kf.locator('.qblock:not(.locked) .opt').nth(idx));
    step = await nextStep(kf, q.n, 30000);
  }
  rec.notes.push(`stranger: ${n} questions, outcome screen ${step}`);
  // the night manager reacts on the phone: "I'm coming" (a stranger never gets a released key in this film).
  // As soon as the call card is up, the phone is zoomed (1.4x) so that its buttons can be read at 1080p.
  const sf = await (await rec.page.$('#sideFrame')).contentFrame();
  try {
    const coming = sf.getByRole('button', { name: "I'm coming" }).first();
    await coming.waitFor({ state: 'visible', timeout: 8000 });
    await rec.page.evaluate(() => {
      const r = document.querySelector('.robot'); const s = document.getElementById('side');
      r.style.transition = s.style.transition = 'transform .7s ease, left .7s ease';
      r.style.transformOrigin = s.style.transformOrigin = '0 0';
      r.style.transform = 'scale(.66)';
      s.style.left = '1000px'; s.style.top = '16px'; s.style.transform = 'scale(1.4)';
      const b = document.getElementById('badge'); if (b) { b.style.right = 'auto'; b.style.left = '60px'; b.style.top = '600px'; }
    });
    rec.notes.push('staff phone: zoomed at ' + rec.at().toFixed(1) + ' s');
    await sleep(2600);   // the zoomed call card stays readable while the narrator says "I'm coming"
    await waitUntil(rec, T5 + s5.len - 3.6);
    await tap(rec, coming);
    rec.marks.coming = rec.at();
    rec.notes.push('staff phone: tapped I\'m coming');
    await sleep(2200);
  } catch (e) { rec.notes.push('staff phone: no call card to tap (' + String(e).slice(0, 80) + ')'); }
  await waitUntil(rec, T5 + s5.len + 0.3);
  return closePage(rec, clip, { variant: 'tap', outcome: step, questions: n });
}

// ------------------------------------------------------------------ run
const CLIPS = {
  open: (b) => card(b, 'open', 'open.html'),
  lena: async (b) => {
    if (!args['voice-scenes']) return lena(b);
    try { return await lenaVoice(b); } catch (e) {
      if (CURRENT) await CURRENT.ctx.close().catch(() => {});
      console.log('shoot: lena voice variant failed (' + String(e).split('\n')[0].slice(0, 160) + '); shooting the tap version');
      const m = await lena(b);
      m.notes.push('voice variant failed: ' + String(e).split('\n')[0].slice(0, 160));
      fs.writeFileSync(path.join(WORK, 'clips', 'lena.json'), JSON.stringify(m, null, 1));
      return m;
    }
  },
  stranger,
  how: (b) => card(b, 'how', 'how.html'),
  measured: (b) => card(b, 'measured', 'measured.html'),
  limits: (b) => card(b, 'limits', 'limits.html'),
  close: (b) => card(b, 'close', 'close.html'),
};
// ------------------------------------------------------------------ the host beside the robot screen (--host 1)
// After narrate.py has placed the voices: Hemy, large enough to read, in the free corner below the door panel for
// the robot-screen scenes (film critic, finding 10). It talks while Hemy's lines play (mouth on the words' own
// timings), listens and looks at the screen while Lena or the night manager speak, and reacts only after a decision
// (never right or wrong during the questions). One recording of web/host.html; tools/assemble.py lays its corner
// over the film (clips/host.json: window = the film seconds it covers).
function hostWindow() {
  let t = 0, w0 = null, w1 = null;
  for (const s of SC.scenes) {
    if (!s.page && w0 === null) w0 = t;
    if (!s.page && (w1 === null || w1 === t)) w1 = t + s.len;
    t += s.len;
  }
  return [w0, w1];
}
function hostTimeline(w0, w1) {
  const nar = JSON.parse(fs.readFileSync(path.join(WORK, 'narration.json'), 'utf8'));
  const film = {}; let t = 0;
  for (const s of SC.scenes) { film[s.id] = t; t += s.len; }
  const hemy = [{ at: 0, do: 'listen' }], speak = [], look = ['0:-0.9,-0.35'];
  const lines = (nar.lines || []).filter((l) => l.start >= w0 - 0.2 && l.start < w1).sort((a, b) => a.start - b.start);
  for (const l of lines) {
    const a = Math.max(0, l.start - w0), b = Math.min(w1 - w0, a + (l.dur || 1));
    if (l.role === 'hemy') {
      hemy.push({ at: a, do: 'talk' }, { at: b + 0.05, do: 'listen' });
      look.push(`${a.toFixed(2)}:0.1,0.05`, `${(b + 0.05).toFixed(2)}:-0.9,-0.35`);
      // the mouth moves on the words' own timings (ElevenLabs; tools/eleven.py already scales them for atempo)
      const f = 1;
      const ws = (l.words && l.words.length) ? l.words : [{ start: 0, end: (l.dur || 1) / f }];
      let cur = null;
      for (const w of ws) {
        if (cur && w.start - cur.end < 0.28) cur.end = w.end;
        else { if (cur) speak.push({ start: a + cur.start * f, end: Math.min(b, a + cur.end * f) }); cur = { start: w.start, end: w.end }; }
      }
      if (cur) speak.push({ start: a + cur.start * f, end: Math.min(b, a + cur.end * f) });
    } else {
      look.push(`${a.toFixed(2)}:-0.95,-0.3`);   // a guest or the night manager speaks: look at the screen, listen
    }
  }
  // after a decision only: Lena's key (s4) and the stranger sent to the night manager (s5's 'coming' line)
  const key = film['s4-key'];
  if (key !== undefined && key >= w0 && key < w1) hemy.push({ at: key - w0 + 1.2, do: 'nod' }, { at: key - w0 + 3.0, do: 'happy' });
  const mgr = lines.find((l) => l.role === 'manager');
  if (mgr) hemy.push({ at: mgr.start - w0 + 0.3, do: 'reassure' });
  hemy.sort((x, y) => x.at - y.at);
  return { hemy, speak: speak.map(({ start, end }) => ({ start: +start.toFixed(2), end: +end.toFixed(2) })), look: look.join(';') };
}
if (args.host) {
  const [w0, w1] = hostWindow();
  if (w0 === null) { console.log('shoot: no robot-screen scenes; no host'); process.exit(0); }
  const tl = hostTimeline(w0, w1);
  const browser = await chromium.launch({ args: ['--no-sandbox'] });
  let ok = true;
  try {
    const rec = await openPage(browser, 'host');
    await rec.page.goto(CARD_BASE + 'video/host.html', { waitUntil: 'load' });
    await rec.page.evaluate(() => window.V.ready());
    await rec.page.evaluate((look) => { const h = document.querySelector('[data-hemy]'); if (h) h.dataset.look = look; }, tl.look);
    await sleep(500);
    rec.marks.host = rec.at();
    await rec.page.evaluate((x) => window.V.start(x), { hemy: tl.hemy, speak: tl.speak });
    await sleep((w1 - w0) * 1000 + 400);
    await closePage(rec, 'host', { window: [w0, w1], timeline: tl });
    console.log(`shoot: host ok (${(w1 - w0).toFixed(1)} s, film ${w0}-${w1} s; ${tl.speak.length} speaking windows)`);
  } catch (e) {
    ok = false;
    if (CURRENT) await CURRENT.ctx.close().catch(() => {});
    fs.writeFileSync(path.join(WORK, 'clips', 'host.json'), JSON.stringify({ ok: false, clip: 'host', error: String(e && e.stack || e).slice(0, 800) }, null, 1));
    console.log('shoot: host FAILED: ' + String(e).split('\n')[0]);
  }
  await browser.close();
  process.exit(ok ? 0 : 1);
}
try { HEALTH_MODE = (await get('/api/health')).mode || ''; } catch (e) { /* the clips report it */ }
const browser = await chromium.launch({ args: ['--no-sandbox', '--autoplay-policy=no-user-gesture-required',
  '--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream'] });
const summary = [];
const CARDS = new Set(SC.scenes.filter((x) => x.page).map((x) => x.clip));
for (const clip of clipsInOrder) {
  if (ONLY && !ONLY.includes(clip)) continue;
  if (args['cards-only'] && !CARDS.has(clip)) continue;
  if (!CLIPS[clip]) { summary.push({ clip, ok: false, error: 'no script for this clip' }); continue; }
  const t = Date.now();
  try {
    const m = await CLIPS[clip](browser);
    summary.push({ clip, ok: true, secs: Math.round((Date.now() - t) / 100) / 10, notes: m.notes });
    console.log(`shoot: ${clip} ok (${m.notes.join('; ') || 'no notes'})`);
  } catch (e) {
    if (CURRENT) await CURRENT.ctx.close().catch(() => {});
    const meta = { ok: false, clip, error: String(e && e.stack || e).slice(0, 800), shot_at: new Date().toISOString() };
    fs.writeFileSync(path.join(WORK, 'clips', clip + '.json'), JSON.stringify(meta, null, 1));
    summary.push({ clip, ok: false, error: meta.error.split('\n')[0] });
    console.log(`shoot: ${clip} FAILED: ${meta.error.split('\n')[0]}`);
  }
}
await browser.close();
fs.writeFileSync(path.join(WORK, 'shoot.json'), JSON.stringify(summary, null, 1));
