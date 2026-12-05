// Record one lost-key session on the REAL kiosk, for stage slides 3 and 4 (demo-how builder, Fri 4 Dec 2026).
//
// It starts a private backend in LIVE mode (Apertus at LLM_BASE_URL) on SCRATCH copies of src/hotel and a fresh state
// folder, gives the synthetic stay S0030 ("Lena", room 405) the illustrative evening of slide 2 (asked about breakfast
// at check-in, Rivella from the minibar, a wake-up call for 07:30, two beers at the bar), sets the hotel clock to about
// 01:06, then drives the kiosk page itself in headless Chromium (Playwright) at 1280 x 800, the way a guest would:
// tap Deutsch, tap "lost key", type the room on the keypad, answer every question with the option her stay holds,
// except the minibar question, which she TYPES ("Rivella, glaub ich") and then confirms with a tap.
// Nothing outside the scratch folder is touched; the backend is stopped at the end.
//
// Writes into this folder:
//   session.json      {meta, events: [{event, t, data}], screens: [{t, src, label}]}: the SSE events exactly as the
//                     backend sent them (every raw `room` replaced by room_masked "•••"), t = ms from the first event;
//                     screens = which kiosk screenshot was on the robot from time t.
//   kiosk-*.png       the kiosk screens (1280 x 800 CSS px at 1.5x). The room is never visible on them: the keypad
//                     shows dots and the result screen masks the room.
//
//   node record_demo.mjs [--port 8006] [--scratch DIR]
// The stage plays the result under a REPLAY badge, captioned "Recorded demo session (replay). Not a measurement."

import { createRequire } from 'module';
import { spawn, execFileSync } from 'child_process';
import fs from 'fs';
import os from 'os';
import path from 'path';
import { fileURLToPath } from 'url';

const require = createRequire('/home/user/.local/share/mise/installs/playwright/1.65.1/node_modules/');
const { chromium } = require('playwright');

const HERE = path.dirname(fileURLToPath(import.meta.url));
const HEMY = path.resolve(HERE, '../../../../..');           // .../hemy
const SRC = path.join(HEMY, 'src');
const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; };
const PORT = +arg('port', 8006);
const BASE = 'http://127.0.0.1:' + PORT;
const SCRATCH = arg('scratch', fs.mkdtempSync(path.join(os.tmpdir(), 'hemy-demo-rec-')));
const ROOM = '405';
const TYPED = 'Rivella, glaub ich';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const log = (...a) => console.error('[rec]', ...a);

// ---------------------------------------------------------------------------------------------- scratch hotel
function prepareScratch() {
  const hotel = path.join(SCRATCH, 'hotel');
  const state = path.join(SCRATCH, 'state');
  fs.rmSync(hotel, { recursive: true, force: true });
  fs.rmSync(state, { recursive: true, force: true });
  fs.cpSync(path.join(SRC, 'hotel'), hotel, { recursive: true });
  fs.mkdirSync(state, { recursive: true });
  const now = new Date();
  const ymd = (d) => d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
  const today = ymd(now);
  const dep = new Date(now.getTime() + 2 * 86400000);
  const pmsPath = path.join(hotel, 'pms.json');
  const pms = JSON.parse(fs.readFileSync(pmsPath, 'utf8'));
  let found = false;
  for (const s of pms) {
    if (s.stay_id === 'S0030') {
      Object.assign(s, { arrival: today, departure: ymd(dep), nights: 2, checked_in_at: today + 'T18:52:10+01:00', checked_in_via: 'hemy', status: 'in_house' });
      found = true;
      if (s.room !== ROOM) throw new Error('S0030 is not in room ' + ROOM + ' in this seed: ' + s.room);
    }
  }
  if (!found) throw new Error('stay S0030 not found in the seed');
  fs.writeFileSync(pmsPath, JSON.stringify(pms, null, 1));
  const rewrite = (name, add) => {
    const p = path.join(hotel, name);
    const lines = fs.readFileSync(p, 'utf8').split('\n').filter((ln) => ln.trim() && JSON.parse(ln).room !== ROOM);
    add.forEach((x) => lines.push(JSON.stringify(x)));
    fs.writeFileSync(p, lines.join('\n') + '\n');
  };
  rewrite('hemy_checkin.jsonl', [{ ts: today + 'T18:53:40+01:00', room: ROOM, topic: 'breakfast', stay_id: 'S0030' }]);
  rewrite('minibar.jsonl', [{ ts: today + 'T19:15:02+01:00', room: ROOM, item: 'Rivella', stay_id: 'S0030' }]);
  rewrite('requests.jsonl', [{ ts: today + 'T21:30:12+01:00', room: ROOM, kind: 'wake_up', detail: '07:30', stay_id: 'S0030' }]);
  rewrite('pos.jsonl', [{ ts: today + 'T22:40:31+01:00', room: ROOM, outlet: 'bar', items: ['Beer', 'Beer'], stay_id: 'S0030' }]);
  // hotel clock: about 01:06 tonight
  const target = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1, 1, 6, 0);
  const offset = Math.round((target - now) / 60000);
  return { hotel, state, offset };
}

// the guest knows her own evening: the option the engine holds as true for the current question
function trueOption(stateDir, sid) {
  const py = 'import json,sqlite3,sys\ncon=sqlite3.connect(sys.argv[1])\nrow=con.execute("SELECT state FROM sessions WHERE sid=?",(sys.argv[2],)).fetchone()\nst=json.loads(row[0]) if row else {}\nids=(st.get("current") or {}).get("true_ids") or []\nprint(ids[0] if ids else "dk")';
  return execFileSync('python3', ['-c', py, path.join(stateDir, 'hemy.sqlite'), sid]).toString().trim();
}

// ---------------------------------------------------------------------------------------------- SSE listener
function mask(d) {
  if (Array.isArray(d)) return d.map(mask);
  if (d && typeof d === 'object') {
    const o = {};
    for (const k of Object.keys(d)) { if (k === 'room') { o.room_masked = '•••'; continue; } o[k] = mask(d[k]); }
    if ('room_masked' in o) o.room_masked = '•••';
    return o;
  }
  return d;
}
function listen(events) {
  const ctrl = new AbortController();
  const done = (async () => {
    const r = await fetch(BASE + '/api/stream', { headers: { Accept: 'text/event-stream' }, signal: ctrl.signal });
    const rd = r.body.getReader();
    const dec = new TextDecoder();
    let buf = '';
    let name = null; let data = [];
    for (;;) {
      const { value, done } = await rd.read();
      if (done) return;
      buf += dec.decode(value, { stream: true });
      let i;
      while ((i = buf.indexOf('\n')) >= 0) {
        const line = buf.slice(0, i).replace(/\r$/, '');
        buf = buf.slice(i + 1);
        if (line === '') {
          if (name && data.length) {
            let obj; try { obj = JSON.parse(data.join('\n')); } catch (e) { obj = data.join('\n'); }
            events.push({ at: Date.now(), event: name, data: obj });
          }
          name = null; data = [];
        } else if (line.startsWith('event:')) name = line.slice(6).trim();
        else if (line.startsWith('data:')) data.push(line.slice(5).replace(/^ /, ''));
      }
    }
  })().catch(() => {});
  return { stop: () => ctrl.abort(), done };
}

// ---------------------------------------------------------------------------------------------- main
const { hotel, state, offset } = prepareScratch();
log('scratch', SCRATCH, 'clock offset', offset, 'min');
const env = Object.assign({}, process.env, {
  HEMY_MODE: 'live', HEMY_DATA: hotel, HEMY_STATE: state, HEMY_CLOCK_OFFSET_MIN: String(offset),
  LLM_BASE_URL: process.env.LLM_BASE_URL || 'http://127.0.0.1:18080/v1', LLM_NAME: process.env.LLM_NAME || 'apertus', LLM_API_KEY: process.env.LLM_API_KEY || 'none',
});
const proc = spawn(path.join(HEMY, '.venv/bin/uvicorn'), ['hemy.api:app', '--host', '127.0.0.1', '--port', String(PORT), '--log-level', 'warning'], { cwd: SRC, env, stdio: ['ignore', 'inherit', 'inherit'] });
let browser = null;
const events = [];
const screens = [];
let sse = null;
try {
  let health = null;
  for (let i = 0; i < 80 && !health; i++) { try { const r = await fetch(BASE + '/api/health'); if (r.ok) health = await r.json(); } catch (e) { /* not yet */ } if (!health) await sleep(250); }
  if (!health) throw new Error('backend did not start');
  log('health', JSON.stringify(health));
  if (!health.llm_ok) log('WARNING: Apertus is not answering; the porter will use its fixed texts');
  sse = listen(events);
  await sleep(600);

  browser = await chromium.launch({ args: ['--no-sandbox'] });
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1.5 });
  const page = await ctx.newPage();
  page.on('pageerror', (e) => log('pageerror', e.message));
  let sid = null; let q = null; let greeting = null; let result = null; let confirm = null;
  page.on('response', async (r) => {
    const u = r.url();
    if (u.indexOf('/api/lostkey/') < 0) return;
    let j = null; try { j = await r.json(); } catch (e) { return; }
    if (/\/start$/.test(u)) { sid = j.sid; greeting = j.greeting; }
    else if (/\/question$/.test(u)) { if (j.done) result = j; else q = j; }
    else if (/\/answer$/.test(u)) { if (j.confirm) confirm = j.confirm; else if (j.next && j.next.done) result = j.next; else if (j.next) q = j.next; }
  });
  const shot = async (name, label) => {
    const file = 'kiosk-' + name + '.png';
    await page.screenshot({ path: path.join(HERE, file) });
    screens.push({ at: Date.now(), src: 'assets/demo-how/' + file, label });
    log('shot', file);
  };

  await page.goto(BASE + '/?noidle=1', { waitUntil: 'load' });
  await page.waitForSelector('button.lang', { timeout: 15000 });
  await sleep(2500);
  await shot('attract', 'attract, night');
  await page.click('button.lang[lang="de"]');
  await sleep(2200);
  await shot('home', 'home, night');
  await page.click('button.tile >> nth=0');            // at night the lost-key tile comes first
  await page.waitForSelector('.pad button.key', { timeout: 10000 });
  await sleep(1800);
  for (const d of ROOM.split('')) { await page.click('.pad button.key:has(span.n:text-is("' + d + '"))'); await sleep(420); }
  await sleep(600);
  await shot('room', 'room keypad (dots, no number)');
  await page.click('.pad button.go');

  let typed = false;
  let lastQid = null;
  for (let guard = 0; guard < 12; guard++) {
    // wait for a new question on screen, or the result
    for (let i = 0; i < 160; i++) {
      if (result) break;
      if (q && q.qid !== lastQid && await page.$('.qblock .opt')) break;
      await sleep(100);
    }
    if (result) break;
    if (!q || q.qid === lastQid) throw new Error('no new question appeared');
    lastQid = q.qid;
    await sleep(1300);
    await shot('q' + q.n, 'question ' + q.n);
    const truth = trueOption(state, sid);
    // the question payload carries no family; the SSE `question` event does
    const qev = events.filter((e) => e.event === 'question' && e.data && e.data.sid === sid && e.data.n === q.n).pop();
    const family = (qev && qev.data.family) || q.family || (/minibar/i.test(q.text || '') ? 'minibar' : null);
    log('Q' + q.n, family, JSON.stringify(q.text), 'true:', truth);
    if (!typed && family === 'minibar') {
      typed = true;
      await sleep(1400);
      await page.click('.q-actions button >> nth=0');   // "Antwort tippen"
      await page.waitForSelector('.sheet input.input', { timeout: 5000 });
      await sleep(500);
      await page.type('.sheet input.input', TYPED, { delay: 85 });
      await sleep(700);
      await shot('q' + q.n + '-typed', 'question ' + q.n + ': her typed answer');
      confirm = null;
      await page.press('.sheet input.input', 'Enter');
      for (let i = 0; i < 160 && !confirm && !(q && q.qid !== lastQid) && !result; i++) await sleep(100);
      if (confirm) {
        await page.waitForSelector('.sheet .confirm-h', { timeout: 8000 });
        await sleep(900);
        await shot('q' + q.n + '-confirm', 'question ' + q.n + ': Apertus understood, she confirms');
        log('confirm', JSON.stringify(confirm.text), confirm.option_id === truth ? '(the true option)' : '(NOT the true option: ' + truth + ')');
        await sleep(1500);
        await page.click('.sheet button.primary');
      } else log('no confirm after the typed answer (retry or next)');
      continue;
    }
    await sleep(2300 + Math.round(Math.random() * 900));
    const idx = (q.options || []).findIndex((o) => o.id === truth);
    if (idx < 0) await page.click('.qblock .opt >> nth=-1');   // "I don't know"
    else await page.click('.qblock .opt >> nth=' + idx);
  }
  if (!result) throw new Error('no result');
  await page.waitForSelector('.mint, .lk-human, [data-screen="lk-human"]', { timeout: 15000 }).catch(() => {});
  await sleep(2600);
  await shot('result', 'result: ' + result.outcome);
  await sleep(1500);
  sse.stop();

  // keep this session only: from the greeting (porter say just before session_started) to the end
  let evs = events.filter((e) => !(e.data && typeof e.data === 'object' && e.data.sid && e.data.sid !== sid));
  const k = evs.findIndex((e) => e.event === 'session_started');
  let j = k;
  while (j > 0 && evs[j - 1].data && evs[j - 1].data.sid === sid) j--;
  evs = evs.slice(Math.max(0, j));
  const t0 = evs.length ? evs[0].at : Date.now();
  const outEvents = evs.map((e) => ({ event: e.event, t: e.at - t0, data: mask(e.data) }));
  const outScreens = screens.map((s) => ({ t: s.at - t0, src: s.src, label: s.label }));
  const meta = {
    kind: 'recorded demo session', label: 'Recorded demo session (replay). Not a measurement.',
    how: 'the real kiosk page driven in headless Chromium; synthetic stay S0030 with the illustrative evening of slide 2; hotel clock about 01:06; the minibar answer typed ("' + TYPED + '"), the others tapped',
    mode: health.mode, model: health.model, llm_ok: health.llm_ok, hotel_clock_at_start: health.clock,
    llm: 'Apertus v1.5 8B Q4_K_M, local llama-server ' + env.LLM_BASE_URL,
    greeting, outcome: result.outcome, result_title: result.title, result_message: String(result.message || '').split(ROOM).join('•••'),
    questions: outEvents.filter((e) => e.event === 'question').length,
    recorded_at: new Date().toISOString(),
  };
  fs.writeFileSync(path.join(HERE, 'session.json'), JSON.stringify({ meta, events: outEvents, screens: outScreens }, null, 1) + '\n');
  log('wrote session.json:', outEvents.length, 'events,', outScreens.length, 'screens, outcome', result.outcome);
} finally {
  if (sse) sse.stop();
  if (browser) await browser.close().catch(() => {});
  proc.kill('SIGTERM');
  await sleep(800);
  try { proc.kill('SIGKILL'); } catch (e) { /* gone */ }
}
