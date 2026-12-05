// Shared helpers for the integrator's end-to-end tests (Playwright for Node; no build step, no npm install).
// The backend must run on scratch data and state (never the demo's): the tests check guests in, log events,
// reset counters and read the true option of a question straight from the state database (tests only).
import { createRequire } from 'module';
import { spawnSync } from 'child_process';
import fs from 'fs';

const PW_DIR = process.env.PLAYWRIGHT_DIR || '/home/user/.local/share/mise/installs/playwright/1.65.1/node_modules/';
const require = createRequire(PW_DIR);
export const { chromium } = require('playwright');

export const BASE = (process.env.BASE || 'http://127.0.0.1:8001/').replace(/\/?$/, '/');
// These tests check guests in, log events and reset the night's counters: never against the real server.
if (/:8000$/.test(new URL(BASE).origin) && !process.env.ALLOW_REAL) {
  console.error('Refusing to run against :8000 (the real server): start a scratch server and set BASE (docs/RUNBOOK.md section 7).');
  process.exit(2);
}
export const STATE = process.env.HEMY_STATE || '';
export const DATA = process.env.HEMY_DATA || '';
export const OUT = process.env.OUT || '';
const PY = process.env.PY || new URL('../../../.venv/bin/python', import.meta.url).pathname;
if (OUT) fs.mkdirSync(OUT, { recursive: true });

// ------------------------------------------------------------------ results
export const results = [];
export const timings = [];   // {test, step, ms}
export const info = (name, detail) => console.log(`INFO  ${name}${detail ? '  (' + detail + ')' : ''}`);
export function ok(name, cond, detail) {
  results.push({ name, pass: !!cond, detail: detail || '' });
  console.log(`${cond ? 'PASS' : 'FAIL'}  ${name}${detail ? '  (' + detail + ')' : ''}`);
  return !!cond;
}
export function timed(test, step, ms) { timings.push({ test, step, ms: Math.round(ms) }); }
export function finish(extra) {
  const failed = results.filter((r) => !r.pass).length;
  if (timings.length) {
    console.log('\nSTEP TIMINGS (ms)');
    for (const t of timings) console.log(`  ${t.test.padEnd(26)} ${t.step.padEnd(46)} ${String(t.ms).padStart(6)}`);
  }
  console.log(`\n${results.length - failed} passed, ${failed} failed`);
  if (process.env.RESULTS) fs.writeFileSync(process.env.RESULTS, JSON.stringify(Object.assign({ base: BASE, results, timings }, extra || {}), null, 2));
  return failed;
}

// ------------------------------------------------------------------ staff token (docs/HARDENING.md)
// The scratch server's token: HEMY_STAFF_TOKEN, else <HEMY_STATE>/staff.token (the server writes it at start).
// '' when the server runs with HEMY_STAFF_TOKEN=off. Sent only on the staff, desk and event routes, so the guest
// routes are tested the way the kiosk calls them (no token).
function readToken() {
  const env = (process.env.HEMY_STAFF_TOKEN || '').trim();
  if (env) return env.toLowerCase() === 'off' ? '' : env;
  try { return fs.readFileSync(STATE + '/staff.token', 'utf8').trim(); } catch (e) { return ''; }
}
export const STAFF_TOKEN = readToken();
const staffHeader = (path, opts) => (STAFF_TOKEN && !(opts && opts.anon) && /^\/api\/(desk|staff|events)\b/.test(path) ? { 'X-Hemy-Staff': STAFF_TOKEN } : {});
// a staff page address that logs this browser in: /desk?key=TOKEN (the server sets the cookie and redirects)
export function staffUrl(path) {
  if (!STAFF_TOKEN) return BASE + path;
  return BASE + path + (path.includes('?') ? '&' : '?') + 'key=' + encodeURIComponent(STAFF_TOKEN);
}

// ------------------------------------------------------------------ HTTP
// opts.anon: never send the staff token (to test what a guest device gets)
export async function get(path, opts) {
  const t0 = Date.now();
  const r = await fetch(BASE.replace(/\/$/, '') + path, { headers: staffHeader(path, opts) });
  const data = await r.json().catch(() => ({}));
  return Object.assign(data, { _status: r.status, _ms: Date.now() - t0 });
}
export async function post(path, body, opts) {
  const t0 = Date.now();
  const r = await fetch(BASE.replace(/\/$/, '') + path, { method: 'POST', headers: Object.assign({ 'content-type': 'application/json' }, staffHeader(path, opts), (opts && opts.headers) || {}), body: JSON.stringify(body || {}) });
  const data = await r.json().catch(() => ({}));
  return Object.assign(data, { _status: r.status, _ms: Date.now() - t0 });
}

// ------------------------------------------------------------------ state database (test only: the kiosk never sees this)
function py(code, ...args) {
  if (!STATE || !fs.existsSync(STATE + '/hemy.sqlite')) throw new Error('Set HEMY_STATE to the backend state folder (hemy.sqlite).');
  const r = spawnSync(PY, ['-c', code, STATE + '/hemy.sqlite', ...args], { encoding: 'utf8' });
  if (r.status !== 0) throw new Error('python: ' + r.stderr);
  return JSON.parse(r.stdout || 'null');
}
export function truth(sid) {
  return py(`import sqlite3, json, sys
db = sqlite3.connect(sys.argv[1])
row = db.execute("select state from sessions where sid=?", (sys.argv[2],)).fetchone()
cur = (json.loads(row[0]) if row else {}).get('current') or {}
print(json.dumps({"qid": cur.get("qid"), "true_ids": cur.get("true_ids") or [], "ids": [o["id"] for o in cur.get("options") or []]}))`, sid);
}
export function sessionRow(sid) {
  return py(`import sqlite3, json, sys
db = sqlite3.connect(sys.argv[1])
db.row_factory = sqlite3.Row
row = db.execute("select sid, room, outcome, status, caps, known, seq from sessions where sid=?", (sys.argv[2],)).fetchone()
print(json.dumps(dict(row) if row else {}))`, sid);
}

// ------------------------------------------------------------------ hotel data
export function hotel() {
  const pms = JSON.parse(fs.readFileSync(DATA + '/pms.json', 'utf8'));
  return Array.isArray(pms) ? pms : (pms.stays || []);
}
export function todayIso() {   // the hotel day of gen_hotel.py: before 06:00 it is still yesterday's (SCORING.md Requests 13)
  const d = new Date(new Date(Date.now() - 6 * 3600e3).toLocaleString('en-US', { timeZone: 'Europe/Zurich' }));
  return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
}

// ------------------------------------------------------------------ lost key through the HTTP API (the kiosk's calls)
// mode: 'true' (always the right option), 'random' (a random real option, never "I don't know"), 'dk'
export async function apiLostKey(room, lang, mode, opts) {
  opts = opts || {};
  const s = await post('/api/lostkey/start', { room, lang });
  if (!s.sid) return { error: s };
  let x = await get('/api/lostkey/' + s.sid + '/question');
  const steps = [{ step: 'start', ms: s._ms }, { step: 'question 1', ms: x._ms }];
  let n = 0;
  while (x && !x.done && n < 10) {
    n++;
    if (opts.cancelAfter !== undefined && n > opts.cancelAfter) { await post('/api/lostkey/' + s.sid + '/cancel', {}); return { sid: s.sid, cancelled: true, n: n - 1, steps }; }
    let id = 'dk';
    const real = x.options.filter((o) => o.id !== 'dk').map((o) => o.id);
    if (mode === 'true') id = truth(s.sid).true_ids[0] || 'dk';
    else if (mode === 'random') id = real[Math.floor(Math.random() * real.length)];
    const r = await post('/api/lostkey/' + s.sid + '/answer', { qid: x.qid, option_id: id, response_ms: 3000 });
    steps.push({ step: `answer ${n}`, ms: r._ms });
    x = r.next || r;
  }
  return { sid: s.sid, result: x, n, steps, greeting: s.greeting };
}

// ------------------------------------------------------------------ browser pages
export async function launch() {
  return chromium.launch({ executablePath: process.env.CHROMIUM || undefined, args: ['--no-sandbox', '--disable-gpu'] });   // CHROMIUM: another browser
}
export const errors = [];
export function watch(page, tag) {
  page.on('pageerror', (e) => errors.push(`${tag}: ${String(e)}`));
  page.on('console', (m) => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errors.push(`${tag}: ${m.text()}`); });
  page.on('response', (r) => { if (r.status() >= 500) errors.push(`${tag}: HTTP ${r.status()} ${r.url()}`); });
  page.on('requestfailed', (r) => { const u = r.url(); if (!/\/api\/stream|character\.json/.test(u) && !/ERR_ABORTED/.test(String(r.failure() && r.failure().errorText))) errors.push(`${tag}: request failed ${u} ${r.failure() && r.failure().errorText}`); });
  return page;
}
// every /api call of a page, with its duration (for the latency table)
export function apiLog(page) {
  const log = [];
  const start = new Map();
  page.on('request', (r) => { if (r.url().includes('/api/')) start.set(r, Date.now()); });
  page.on('requestfinished', (r) => { if (start.has(r)) log.push({ path: new URL(r.url()).pathname.replace(/\/lostkey\/[^/]+\//, '/lostkey/{sid}/').replace(/\/checkin\/[^/]+\/(document|confirm)/, '/checkin/{cid}/$1'), method: r.method(), ms: Date.now() - start.get(r) }); });
  return log;
}
export async function kiosk(browser, q, vp) {
  const page = watch(await browser.newPage({ viewport: vp || { width: 1280, height: 800 } }), 'kiosk');
  await page.goto(BASE + '?' + new URLSearchParams(Object.assign({ noidle: '1' }, q || {})));
  await page.waitForSelector('[data-screen="attract"]');
  return page;
}
export const screen = (page, name, timeout) => page.waitForSelector(`#stage > [data-screen="${name}"]`, { timeout: timeout || 20000 });
export const tapText = (page, text) => page.locator('#stage > .screen').last().locator('button', { hasText: text }).first().click();
export async function shot(page, name, wait) {
  if (!OUT) return;
  await page.waitForTimeout(wait === undefined ? 1300 : wait);
  await page.screenshot({ path: `${OUT}/${name}.png` });
}
export async function keypad(page, room) {
  for (const d of room) await page.locator('.pad .key', { hasText: new RegExp(`^${d}$`) }).first().click();
  await page.locator('.pad .key.go').click();
}
export async function toHome(page) {
  await page.mouse.click(640, 400);
  await screen(page, 'home');
}
// home -> Lost key -> keypad; resolves to the first screen after the keypad ('lk-question' | 'lk-human') and its time
export async function kioskLostKey(page, room) {
  await toHome(page);
  await page.locator('.tile', { hasText: 'Lost key' }).first().click();
  await screen(page, 'lk-room');
  const t0 = Date.now();
  await keypad(page, room);
  const first = await Promise.race([
    page.waitForFunction(() => { const s = window.__hemy.st; return s.screen === 'lk-question' && s.lk && s.lk.q && !s.lk.busy; }, null, { timeout: 30000 }).then(() => 'lk-question'),
    screen(page, 'lk-human', 30000).then(() => 'lk-human'),
    screen(page, 'lk-key', 30000).then(() => 'lk-key'),
  ]);
  return { first, ms: Date.now() - t0 };
}
// answer until an outcome screen. mode 'true' | 'dk' | 'random'. Returns {out, n, steps:[ms], screens:[...]}
// A session has at most 6 questions plus HEMY_EXTRA_QUESTIONS (up to 2) more between the bars: 8 answers, then
// one more look for the outcome screen (docs/night/SCORING.md, Q8c).
const MAX_ANSWERS = 8;
export async function kioskAnswerAll(page, mode, room) {
  const steps = [];
  const screens = [];
  const ns = [];
  for (let i = 0; i <= MAX_ANSWERS; i++) {
    const which = await Promise.race([
      screen(page, 'lk-key', 30000).then(() => 'lk-key'),
      screen(page, 'lk-human', 30000).then(() => 'lk-human'),
      page.waitForFunction((n) => { const s = window.__hemy.st; const q = s.lk && s.lk.q; return s.screen === 'lk-question' && q && q.n > n && !s.lk.busy && document.querySelector('.qblock:not(.locked) .opt'); }, i, { timeout: 30000 }).then(() => 'q'),
    ]);
    screens.push(which === 'q' ? 'lk-question' : which);
    if (which !== 'q') return { out: which, n: i, steps, screens, ns };
    if (room && await page.evaluate((r) => document.body.innerText.includes(r), room)) ok(`room number never shown during questions (room ${room})`, false, 'found on question ' + (i + 1));
    const q = await page.evaluate(() => window.__hemy.st.lk.q);
    ns.push(q.n);
    let id = 'dk';
    const real = q.options.filter((o) => o.id !== 'dk').map((o) => o.id);
    if (mode === 'true') id = truth(q.sid).true_ids[0] || 'dk';
    else if (mode === 'random') id = real[Math.floor(Math.random() * real.length)];
    const idx = q.options.findIndex((o) => o.id === id);   // the kiosk renders the options in this order
    const t0 = Date.now();
    await page.locator('.qblock:not(.locked) .opt').nth(idx).click();
    await Promise.race([
      page.waitForFunction((n) => { const s = window.__hemy.st; return (s.lk && s.lk.q && s.lk.q.n > n && !s.lk.busy) || s.screen === 'lk-key' || s.screen === 'lk-human'; }, q.n, { timeout: 30000 }),
    ]);
    steps.push(Date.now() - t0);
  }
  return { out: 'too many questions', n: MAX_ANSWERS + 1, steps, screens, ns };
}
