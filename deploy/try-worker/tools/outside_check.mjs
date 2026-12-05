// Check Hemy's public test instance from outside, as a tester would: https://hemy.vexeralabs.com (Worker, tunnel,
// 127.0.0.1:8200). Headless Chromium; one browser at a time.
//
//   node deploy/try-worker/tools/outside_check.mjs                 # all checks
//   MAP_IP=104.21.86.175 node ...                                  # when this laptop's DNS does not know the name
//   GUEST_TAP=404 GUEST_VOICE=409 STRANGER=105 OUT=/tmp/x node ... # rooms (from state/try/cards.json), screenshots
//
// 1. /try says the test version is up and deals a guest and a stranger card; "Open Hemy" opens the robot screen
//    (390x844 and 1280x800).
// 2. A whole lost-key session as the guest of a card, by taps (390x844), the open question answered by typing.
// 3. The same by voice (1280x800): the room number and every answer spoken through a fake microphone (Piper speaks
//    the option's words into a WebAudio stream that replaces getUserMedia), "Yes" on what Hemy understood; the open
//    question answered by voice.
// 4. A stranger who knows only the room number taps "I don't know": no key.
// 5. The open answers are stored with a verdict (GET /api/staff/open-answers on 127.0.0.1:8200, staff token).
// 6. A note sent from the feedback box on /try arrives on the board (board token from state/try.env, never printed).
// The true option of a question is read from the instance's state database, as src/tests/e2e/lib.mjs truth() does.
import { createRequire } from 'module';
import { execFileSync } from 'child_process';
import { readFileSync, mkdirSync } from 'fs';
const require = createRequire('/home/user/.local/share/mise/installs/playwright/1.65.1/node_modules/');
const { chromium } = require('playwright');

const REPO = new URL('../../../', import.meta.url).pathname;
const T = REPO + 'state/try/';
const PY = REPO + '.venv/bin/python';
const PUBLIC = 'https://hemy.vexeralabs.com';
const OUT = process.env.OUT || '';
if (OUT) mkdirSync(OUT, { recursive: true });
const PIPER = process.env.HOME + '/models/hemy-voice/piper-venv/bin/piper';
const VOICE = process.env.HOME + '/models/hemy-voice/piper/en_GB-cori-medium.onnx';
const cards = JSON.parse(readFileSync(T + 'cards.json', 'utf8'));
const GUEST_TAP = process.env.GUEST_TAP || '404';
const GUEST_VOICE = process.env.GUEST_VOICE || '409';
const STRANGER = process.env.STRANGER || '105';
const results = [];
const ok = (name, pass, detail) => { results.push({ name, pass: !!pass }); console.log(`${pass ? 'PASS' : 'FAIL'}  ${name}${detail ? '  -- ' + detail : ''}`); };
const info = (name, detail) => console.log(`info  ${name}  -- ${detail}`);

function py(code, ...args) { return JSON.parse(execFileSync(PY, ['-c', code, ...args], { encoding: 'utf8' })); }
function truth(sid) {
  return py(`import sqlite3, json, sys
db = sqlite3.connect("file:" + sys.argv[1] + "?mode=ro", uri=True)
row = db.execute("select state from sessions where sid=?", (sys.argv[2],)).fetchone()
cur = (json.loads(row[0]) if row else {}).get("current") or {}
print(json.dumps({"qid": cur.get("qid"), "tid": cur.get("tid"), "true_ids": cur.get("true_ids") or []}))`, T + 'state/hemy.sqlite', sid);
}
function record(room, kind) {   // what the stay had of the open question's kind (catalog names), for the answer
  return py(`import json, sys
sys.path.insert(0, sys.argv[1] + "src")
from pathlib import Path
from hemy.store import HotelData
from hemy.open_answers import record_for
h = HotelData(Path(sys.argv[1] + "hotel"))
print(json.dumps(record_for(h.logs_for(h.in_house_by_room(sys.argv[2])), sys.argv[3])))`, T, room, kind);
}
function speak(text) {          // Piper -> WAV bytes (base64)
  const f = `/tmp/claude-1000/s/965696757333/scratchpad/night/try/say.wav`;
  execFileSync(PIPER, ['-m', VOICE, '-f', f], { input: text });
  return readFileSync(f).toString('base64');
}
const staffToken = readFileSync(T + 'state/staff.token', 'utf8').trim();
async function staff(path) {
  const r = await fetch('http://127.0.0.1:8200' + path, { headers: { 'X-Hemy-Staff': staffToken } });
  return r.json();
}

// a fake microphone: getUserMedia returns a WebAudio stream that plays window.__nextWav once, then silence
const FAKE_MIC = () => {
  window.__nextWav = null;
  window.__micCalls = 0;
  const md = navigator.mediaDevices;
  md.getUserMedia = async () => {
    window.__micCalls++;
    const ctx = new AudioContext({ sampleRate: 16000 });
    await ctx.resume();
    const dest = ctx.createMediaStreamDestination();
    const b64 = window.__nextWav; window.__nextWav = null;
    if (b64) {
      const bytes = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
      const buf = await ctx.decodeAudioData(bytes.buffer);
      const src = ctx.createBufferSource(); src.buffer = buf; src.connect(dest);
      setTimeout(() => src.start(), 400);
    }
    const st = dest.stream;
    st.getTracks().forEach((t) => { const stop = t.stop.bind(t); t.stop = () => { stop(); ctx.close(); }; });
    return st;
  };
};

const args = ['--no-sandbox', '--disable-gpu', '--autoplay-policy=no-user-gesture-required'];
if (process.env.MAP_IP) args.push(`--host-resolver-rules=MAP hemy.vexeralabs.com ${process.env.MAP_IP}`);
const browser = await chromium.launch({ args });
const errors = [];
const ctxOpts = (vp) => ({ viewport: vp, isMobile: vp.width < 500, hasTouch: vp.width < 500, deviceScaleFactor: 1 });
async function newCtx(vp) {
  const c = await browser.newContext(ctxOpts(vp));
  await c.addInitScript(FAKE_MIC);
  return c;
}
function watch(page, tag) {
  page.on('pageerror', (e) => errors.push(`${tag}: ${e}`));
  page.on('response', (r) => { if (r.status() >= 500) errors.push(`${tag}: HTTP ${r.status()} ${r.url()}`); });
  const qs = { sid: null, q: null };
  page.on('response', async (r) => {
    if (!/\/api\/lostkey\//.test(r.url()) || r.request().method() === 'OPTIONS') return;
    try {
      const d = await r.json();
      if (d.sid && /\/start$/.test(r.url())) qs.sid = d.sid;
      const q = d.next && d.next.qid ? d.next : (d.qid ? d : (d.question && d.question.qid ? d.question : null));
      if (q) qs.q = q;
    } catch (e) { /* not json */ }
  });
  return qs;
}
const shot = async (page, name) => { if (OUT) { await page.waitForTimeout(700); await page.screenshot({ path: `${OUT}/${name}.png` }); } };
const screenIs = (page, name, timeout) => page.waitForSelector(`#stage > [data-screen="${name}"]`, { timeout: timeout || 30000 });
const tapText = (page, text) => page.locator('#stage > .screen').last().locator('button', { hasText: text }).first().click();

async function openHemy(c, tag) {
  const page = await c.newPage();
  const qs = watch(page, tag);
  await page.goto(PUBLIC + '/try');
  await page.locator('form[action="/try/enter"] button').click();
  await page.waitForURL(PUBLIC + '/');
  await page.waitForSelector('[data-screen="attract"]', { timeout: 20000 });
  return { page, qs };
}
async function toLostKey(page) {
  await page.mouse.click(200, 300);
  await screenIs(page, 'home');
  await page.locator('.tile', { hasText: 'Lost key' }).click();
  await screenIs(page, 'lk-room');
  await page.waitForTimeout(600);
}
// answer questions until a result or the open question; how(q, truth) -> 'tap:<id>' | 'say:<id>'
async function answerAll(page, qs, how) {
  let n = 0, spoken = 0;
  for (let i = 0; i < 10; i++) {
    const w = await Promise.race([
      screenIs(page, 'lk-key', 60000).then(() => 'lk-key'),
      screenIs(page, 'lk-human', 60000).then(() => 'lk-human'),
      screenIs(page, 'lk-open', 60000).then(() => 'lk-open'),
      page.waitForFunction((qid) => { const b = document.querySelector('.qblock:not(.locked) .opt'); return b && b.closest('.qblock') && document.querySelectorAll('.qblock:not(.locked) .opt').length > 1; }, null, { timeout: 60000 }).then(() => 'q'),
    ]);
    if (w !== 'q') return { out: w, n, spoken };
    let tr = qs.q && qs.sid ? truth(qs.sid) : { qid: null };
    for (let k = 0; k < 50 && (!qs.q || tr.qid !== qs.q.qid); k++) { await page.waitForTimeout(150); tr = truth(qs.sid); }
    const q = qs.q;
    const [mode, id] = how(q, tr).split(':');
    n++;
    if (mode === 'say' && await page.locator('.qblock:not(.locked) .vx-row .mic').count()) {
      const label = (q.options.find((o) => o.id === id) || {}).label || "I don't know";
      await page.evaluate((b) => { window.__nextWav = b; }, speak(label));
      await page.locator('.qblock:not(.locked) .vx-row .mic').click();
      const heard = await page.waitForSelector('.sheet.heard', { timeout: 30000 }).then(() => true, () => false);
      if (heard) {
        const said = (await page.locator('.sheet.heard').innerText()).replace(/\s+/g, ' ').slice(0, 80);
        info(`  q${n} ${tr.tid}: said "${label}"`, `Hemy: "${said}"`);
        await page.locator('.sheet.heard button', { hasText: /^Yes$/ }).click();
        spoken++;
      } else {
        info(`  q${n} ${tr.tid}: said "${label}"`, 'nothing understood: tapped instead');
        await page.locator(`.qblock:not(.locked) .opt[data-id="${id}"]`).click();
      }
    } else {
      await page.locator(`.qblock:not(.locked) .opt[data-id="${id}"]`).click();
    }
    await page.waitForFunction((qid) => !document.querySelector(`.qblock:not(.locked)`) || true, null);
    await page.waitForTimeout(400);
  }
  return { out: 'too many', n, spoken };
}
async function result(page) {
  return Promise.race([screenIs(page, 'lk-key', 30000).then(() => 'lk-key'), screenIs(page, 'lk-human', 30000).then(() => 'lk-human')]).catch(() => 'none');
}
const words = (rec) => (rec.length ? rec.map((x) => x.replace(/\s*\(.*\)/, '').toLowerCase().replace(/_/g, ' ')).join(' and ') : 'nothing');

try {
  // ---------------------------------------------------------------- 1. /try and the robot screen
  {
    const c = await newCtx({ width: 390, height: 844 });
    const page = await c.newPage();
    await page.goto(PUBLIC + '/try');
    const up = await page.locator('.state').innerText();
    await page.waitForFunction(() => /Guest card/i.test(document.getElementById('cards').innerText), null, { timeout: 15000 });
    const cardText = await page.locator('#cards').innerText();
    ok('/try says the test version is up', /Test version is up/.test(up), up);
    ok('/try deals a guest card and a stranger card', /Guest card/i.test(cardText) && /Stranger card/i.test(cardText), cardText.split('\n').slice(0, 2).join(' / '));
    await shot(page, 'try-390');
    await page.locator('form[action="/try/enter"] button').click();
    await page.waitForURL(PUBLIC + '/');
    const att = await page.waitForSelector('[data-screen="attract"]', { timeout: 20000 }).then(() => true, () => false);
    ok('"Open Hemy" opens the robot screen at 390x844', att);
    await shot(page, 'kiosk-390');
    await c.close();
    const c2 = await newCtx({ width: 1280, height: 800 });
    const { page: p2 } = await openHemy(c2, 'k1280');
    ok('the robot screen loads at 1280x800', true);
    await p2.mouse.click(640, 400);
    await screenIs(p2, 'home');
    const mic = await p2.waitForSelector('.home-vx .mic', { timeout: 15000 }).then(() => true, () => false);
    ok('the home screen shows the microphone (voice service reachable through the public address)', mic);
    await shot(p2, 'kiosk-1280-home');
    await c2.close();
  }

  // ---------------------------------------------------------------- 2. the guest by taps (phone size)
  {
    const g = cards.guests.find((x) => x.room === GUEST_TAP);
    const c = await newCtx({ width: 390, height: 844 });
    const { page, qs } = await openHemy(c, 'tap');
    const t0 = Date.now();
    await toLostKey(page);
    for (const d of GUEST_TAP) await page.locator('.pad .key', { hasText: new RegExp(`^${d}$`) }).first().click();
    await page.locator('.pad .key.go').click();
    const r = await answerAll(page, qs, (q, tr) => `tap:${tr.true_ids[0] || 'dk'}`);
    let open = null;
    if (r.out === 'lk-open') {
      const kind = await page.evaluate(() => document.querySelector('[data-screen="lk-open"]').innerText.split('\n')[0]);
      await shot(page, 'open-390');
      const resp = await staff('/api/staff/open-answers');
      open = kind;
      // the record of every kind is short; type it in the tester's own words
      const sid = qs.sid;
      const rows = (resp.rows || []).length;
      const kinds = ['bar', 'restaurant', 'minibar', 'request_kinds'];
      const txt = await page.locator('[data-screen="lk-open"]').innerText();
      const k = /bar\b/i.test(txt) && !/minibar/i.test(txt) ? 'bar' : /minibar/i.test(txt) ? 'minibar' : /restaurant/i.test(txt) ? 'restaurant' : 'request_kinds';
      await page.fill('[data-screen="lk-open"] .input', words(record(GUEST_TAP, k)));
      await tapText(page, 'Send');
      info('open question (typed)', `"${txt.split('\n')[0]}" -> "${words(record(GUEST_TAP, k))}" (${rows} rows before)`);
    }
    const res = r.out === 'lk-open' ? await result(page) : r.out;
    const msg = (await page.locator('#stage > .screen').last().innerText()).replace(/\s+/g, ' ').slice(0, 140);
    ok(`guest of card ${GUEST_TAP} (${g.name}) by taps: a key`, res === 'lk-key', `${res} after ${r.n} questions, ${Math.round((Date.now() - t0) / 1000)} s; open question ${r.out === 'lk-open' ? 'shown' : 'NOT shown'}; "${msg}"`);
    ok('the open question came before the result (shadow)', r.out === 'lk-open');
    await shot(page, 'result-tap-390');
    await c.close();
  }

  // ---------------------------------------------------------------- 3. the guest by voice (1280x800)
  {
    const g = cards.guests.find((x) => x.room === GUEST_VOICE);
    const c = await newCtx({ width: 1280, height: 800 });
    const { page, qs } = await openHemy(c, 'voice');
    const t0 = Date.now();
    await toLostKey(page);
    await page.evaluate((b) => { window.__nextWav = b; }, speak(GUEST_VOICE.split('').map((d) => ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine'][+d]).join(' ')));
    await page.click('[data-screen="lk-room"] .vx-row .mic');
    const rh = await page.waitForSelector('.sheet.room-heard', { timeout: 30000 }).then(() => true, () => false);
    const rhText = rh ? (await page.locator('.sheet.room-heard').innerText()).replace(/\s+/g, ' ') : '';
    ok(`the room number by voice: Hemy heard ${GUEST_VOICE}`, rh && rhText.includes(GUEST_VOICE), rhText.slice(0, 80));
    await shot(page, 'room-heard-1280');
    if (rh) await page.locator('.sheet.room-heard button', { hasText: /^Yes$/ }).click();
    else { for (const d of GUEST_VOICE) await page.locator('.pad .key', { hasText: new RegExp(`^${d}$`) }).first().click(); await page.locator('.pad .key.go').click(); }
    const r = await answerAll(page, qs, (q, tr) => `say:${tr.true_ids[0] || 'dk'}`);
    if (r.out === 'lk-open') {
      const txt = await page.locator('[data-screen="lk-open"]').innerText();
      const k = /minibar/i.test(txt) ? 'minibar' : /\bbar\b/i.test(txt) ? 'bar' : /restaurant/i.test(txt) ? 'restaurant' : 'request_kinds';
      const w = words(record(GUEST_VOICE, k));
      await page.evaluate((b) => { window.__nextWav = b; }, speak(w));
      await page.click('[data-screen="lk-open"] .mic');
      const got = await page.waitForFunction(() => document.querySelector('[data-screen="lk-open"] .input').value.length > 0, null, { timeout: 30000 }).then(() => true, () => false);
      const val = await page.inputValue('[data-screen="lk-open"] .input');
      info('open question (spoken)', `"${txt.split('\n')[0]}" said "${w}" -> field "${val}"`);
      ok('the open question takes a spoken answer into its field', got);
      await shot(page, 'open-voice-1280');
      await tapText(page, 'Send');
    }
    const res = r.out === 'lk-open' ? await result(page) : r.out;
    const msg = (await page.locator('#stage > .screen').last().innerText()).replace(/\s+/g, ' ').slice(0, 140);
    ok(`guest of card ${GUEST_VOICE} (${g.name}) by voice: a key`, res === 'lk-key', `${res} after ${r.n} questions (${r.spoken} spoken), ${Math.round((Date.now() - t0) / 1000)} s; "${msg}"`);
    ok('every question was answered by voice', r.spoken === r.n, `${r.spoken}/${r.n}`);
    await shot(page, 'result-voice-1280');
    await c.close();
  }

  // ---------------------------------------------------------------- 4. the stranger
  {
    const c = await newCtx({ width: 390, height: 844 });
    const { page, qs } = await openHemy(c, 'stranger');
    await toLostKey(page);
    for (const d of STRANGER) await page.locator('.pad .key', { hasText: new RegExp(`^${d}$`) }).first().click();
    await page.locator('.pad .key.go').click();
    const r = await answerAll(page, qs, () => 'tap:dk');
    if (r.out === 'lk-open') { await tapText(page, 'Skip'); }
    const res = r.out === 'lk-open' ? await result(page) : r.out;
    const msg = (await page.locator('#stage > .screen').last().innerText()).replace(/\s+/g, ' ').slice(0, 160);
    ok(`stranger on room ${STRANGER} ("I don't know" to everything): no key`, res === 'lk-human', `${res} after ${r.n} questions; "${msg}"`);
    await shot(page, 'stranger-390');
    await c.close();
  }

  // ---------------------------------------------------------------- 5. the open answers are stored
  {
    await new Promise((r) => setTimeout(r, 15000));   // the reader runs after the reply
    const d = await staff('/api/staff/open-answers');
    const rows = d.rows || [];
    for (const r of rows) info('open answer stored', JSON.stringify({ kind: r.kind, via: r.via, words: r.words, named: r.named, verdict: r.verdict, outcome: r.outcome, ms: r.ms }));
    ok('the open answers of the two guests are stored with a verdict', rows.filter((r) => r.via !== 'skip' && r.verdict).length >= 2, `${rows.length} rows`);
  }

  // ---------------------------------------------------------------- 6. the feedback box and the board
  {
    const env = readFileSync(REPO + 'state/try.env', 'utf8');
    const board = (env.match(/^BOARD_URL=(.*)$/m) || [])[1];
    const c = await newCtx({ width: 390, height: 844 });
    const page = await c.newPage();
    await page.goto(PUBLIC + '/try');
    const note = `outside check ${new Date().toISOString()} (automatic test note, please ignore)`;
    await page.fill('#who', 'check (bot)');
    await page.fill('#text', note);
    await page.click('#send');
    await page.waitForFunction(() => /Sent|Not sent/.test(document.getElementById('sent').textContent), null, { timeout: 15000 });
    ok('a note from the feedback box is accepted', /Sent/.test(await page.locator('#sent').innerText()));
    const rows = board ? await (await fetch(board.replace('/try/board?', '/try/board.json?'))).json() : [];
    ok('the note arrives on the board', rows.some((r) => r.text === note), `${rows.length} notes on the board`);
    await c.close();
  }
} catch (e) {
  ok('no exception', false, String(e && e.stack || e).split('\n').slice(0, 4).join(' | '));
}
ok('no page errors and no HTTP 5xx', errors.length === 0, errors.slice(0, 4).join(' | '));
await browser.close();
const failed = results.filter((r) => !r.pass).length;
console.log(`\n${results.length - failed} passed, ${failed} failed`);
process.exit(failed ? 1 : 0);
