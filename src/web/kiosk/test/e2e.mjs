// End-to-end: the kiosk against the real backend: check-in with one question to Hemy, lost key (FULL, typed answer,
// HUMAN), a leak check, a booking with breakfast and check-out, and the idle wipe (with ?idle=8).
// Night pass (4 Dec): 7. the check-in id never outlives its guest (K1, real backend, walk-in check-ins);
// 8. the night call on the mock layer (K4, K5: key released, manager coming, nobody answers, failed polls, no call);
// 9. the test switches are off when /api/health says "test_switches": false (K2, the answer rewritten in the browser);
// 10. a closed tab cancels its lost-key session (K6, real backend).
// Wave 2 (5 Dec, docs/night/WAVE2.md 9.3): 11. spoken answers, the room number by voice, "I lost my key", the open
// question, the bigger key, phones, on the mock layer; 12. the same against the real routes and voice.js (VOICE_MOCK,
// FAKE_WAV, OPEN=1: see the section).
// The testers' fixes (5 Dec): 13. one greeting on the sleeping screen, the microphone stays, 8 s on "I understood",
// the room pad's digits and keyboard, the speaking hint, Hemy's voice (speak on/off), a day with a request, reduced
// motion, typing on a phone; on the mock layer.
// SKIP=1,2,7 skips sections by number (the K1 section takes about 2 minutes).
// The backend must run with its own scratch data and state, never the demo's:
//   cd src && HEMY_MODE=replay HEMY_DATA=/scratch/hotel HEMY_STATE=/scratch/state ../.venv/bin/uvicorn hemy.api:app --port 8004
//   HEMY_STATE=/scratch/state node src/web/kiosk/test/e2e.mjs
// The staff token is read from HEMY_STAFF_TOKEN or <HEMY_STATE>/staff.token; a server started with
// HEMY_STAFF_TOKEN=off needs none.
// HEMY_STATE is read here only to look up the true option of a question (test only; the kiosk never sees it).
import { createRequire } from 'module';
import { spawnSync } from 'child_process';
import fs from 'fs';
// PW_DIR / PW_MOD: another Playwright (the mise copy went away at 11:36 on 5 Dec; Chromium 106 runs use playwright-core 1.26)
const require = createRequire(process.env.PW_DIR || '/home/user/.local/share/mise/installs/playwright/1.65.1/node_modules/');
const { chromium } = require(process.env.PW_MOD || 'playwright');

const BASE = (process.env.BASE || 'http://127.0.0.1:8004/').replace(/\/?$/, '/');
const STATE = process.env.HEMY_STATE;
const OUT = process.env.OUT || '';
if (!STATE || !fs.existsSync(STATE + '/hemy.sqlite')) { console.error('Set HEMY_STATE to the backend state folder (hemy.sqlite).'); process.exit(2); }

const results = [];
const info = (name, detail) => console.log(`INFO  ${name}${detail ? '  (' + detail + ')' : ''}`);
const ok = (name, cond, detail) => { results.push({ name, pass: !!cond, detail: detail || '' }); console.log(`${cond ? 'PASS' : 'FAIL'}  ${name}${detail ? '  (' + detail + ')' : ''}`); };
// The staff routes this test uses (reset) need the staff token: HEMY_STAFF_TOKEN, else <HEMY_STATE>/staff.token (the
// server writes it at start). None when the server runs with HEMY_STAFF_TOKEN=off. The kiosk page itself never has it.
const STAFF_TOKEN = (() => {
  const env = (process.env.HEMY_STAFF_TOKEN || '').trim();
  if (env) return env === 'off' ? '' : env;
  try { return fs.readFileSync(STATE + '/staff.token', 'utf8').trim(); } catch (e) { return ''; }
})();
async function post(path, body) {
  const headers = { 'content-type': 'application/json' };
  if (STAFF_TOKEN && /^\/api\/(staff|desk)\b/.test(path)) headers['X-Hemy-Staff'] = STAFF_TOKEN;
  const r = await fetch(BASE.replace(/\/$/, '') + path, { method: 'POST', headers, body: JSON.stringify(body || {}) });
  if (r.status === 401) { console.error(`${path}: the server wants the staff token (set HEMY_STAFF_TOKEN, or start the scratch server with HEMY_STAFF_TOKEN=off)`); process.exit(2); }
  return r.json();
}
function truth(sid) {
  const py = `import sqlite3, json, sys
db = sqlite3.connect(sys.argv[1])
row = db.execute("select state from sessions where sid=?", (sys.argv[2],)).fetchone()
cur = (json.loads(row[0]) if row else {}).get('current') or {}
print(json.dumps({"qid": cur.get("qid"), "true_ids": cur.get("true_ids") or [], "ids": [o["id"] for o in cur.get("options") or []]}))`;
  const r = spawnSync('python3', ['-c', py, STATE + '/hemy.sqlite', sid], { encoding: 'utf8' });
  return JSON.parse(r.stdout || '{}');
}

function outcome(sid) {
  const py = `import sqlite3, json, sys
db = sqlite3.connect(sys.argv[1])
row = db.execute("select outcome, status from sessions where sid=?", (sys.argv[2],)).fetchone()
print(json.dumps({"outcome": row[0] if row else None, "status": row[1] if row else None}))`;
  const r = spawnSync('python3', ['-c', py, STATE + '/hemy.sqlite', sid || ''], { encoding: 'utf8' });
  return JSON.parse(r.stdout || '{}');
}

const browser = await chromium.launch({ executablePath: process.env.CHROMIUM || undefined, args: ['--no-sandbox', '--disable-gpu'] });
const errors = [];
async function newPage(q) {
  const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
  page.on('pageerror', (e) => errors.push(String(e)));
  page.on('console', (m) => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errors.push(m.text()); });
  page.on('response', (r) => { if (r.status() >= 500) errors.push(`HTTP ${r.status()} ${r.url()}`); });
  await page.goto(BASE + '?' + new URLSearchParams(Object.assign({ noidle: '1' }, q)));
  await page.waitForSelector('[data-screen="attract"]');
  return page;
}
const screen = (page, name, timeout) => page.waitForSelector(`#stage > [data-screen="${name}"]`, { timeout: timeout || 15000 });
const tapText = (page, text) => page.locator('#stage > .screen').last().locator('button', { hasText: text }).first().click();
const SKIP = new Set(String(process.env.SKIP || '').split(',').filter(Boolean));
// a page exactly as the robot opens it: no test switches in the address
async function rawPage(q) {
  const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
  page.on('pageerror', (e) => errors.push(String(e)));
  page.on('console', (m) => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errors.push(m.text()); });
  await page.goto(BASE + '?' + new URLSearchParams(q));
  await page.waitForSelector('[data-screen="attract"]');
  return page;
}
// every request the page sends to /api/ (method, url, body as text), in order
function recordRequests(page) {
  const list = [];
  page.on('request', (r) => { if (/\/api\//.test(r.url())) list.push({ method: r.method(), url: r.url(), body: r.postData() || '', at: Date.now() }); });
  return list;
}
const shot = async (page, name) => { if (OUT) { await page.waitForTimeout(1300); await page.screenshot({ path: `${OUT}/e2e-${name}.png` }); } };   // after the entrance
async function keypad(page, room) {
  for (const d of room) await page.locator('.pad .key', { hasText: new RegExp(`^${d}$`) }).first().click();
  await page.locator('.pad .key.go').click();
}
// answer questions until an outcome: mode 'true' | 'dk'; returns the outcome screen name
async function answerAll(page, mode, room) {
  for (let i = 0; i < 8; i++) {
    const which = await Promise.race([
      page.waitForSelector('#stage > [data-screen="lk-key"]', { timeout: 20000 }).then(() => 'lk-key'),
      page.waitForSelector('#stage > [data-screen="lk-human"]', { timeout: 20000 }).then(() => 'lk-human'),
      page.waitForFunction((n) => { const q = window.__hemy && window.__hemy.st.lk && window.__hemy.st.lk.q; return q && q.n > n && !window.__hemy.st.lk.busy && document.querySelector('.qblock:not(.locked) .opt'); }, i, { timeout: 20000 }).then(() => 'q'),
    ]);
    if (which !== 'q') return which;
    const leak = await page.evaluate((r) => document.body.innerText.includes(r), room);
    if (leak) ok(`room number never shown during questions (room ${room})`, false, 'found on question ' + (i + 1));
    const q = await page.evaluate(() => window.__hemy.st.lk.q);
    let id = 'dk';
    if (mode === 'true') {
      // the server may write the session's state a moment after it answered: wait until it holds this question
      let tr = truth(q.sid);
      for (let k = 0; k < 30 && q.qid && tr.qid !== q.qid; k++) { await page.waitForTimeout(100); tr = truth(q.sid); }
      id = tr.true_ids[0] || 'dk';
    }
    const label = q.options.find((o) => o.id === id).label;
    // the exact label: "2 adults" must not pick "2 adults, 1 child" (hasText matches a part of the text)
    const exact = new RegExp('^\\s*' + label.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '\\s*$');
    await page.locator('.qblock .opt').filter({ hasText: exact }).first().click();
  }
  return 'too many questions';
}

try {
  const h = await (await fetch(BASE + 'api/health')).json();
  ok('backend health', h.ok, `mode ${h.mode}, model ${h.model}`);
  await post('/api/staff/reset', {});

  // ------------------------------------------------------------------ 1. check-in, then one question to Hemy
  let surname = null;
  for (const s of ['Sutter', 'Ammann', 'Lefebvre', 'Martin', 'Jansen', 'Schneider', 'Weber']) {
    const r = await post('/api/checkin/find', { query: s, lang: 'en' });
    if (r.matches && r.matches.length) { surname = s; break; }
  }
  ok('a booked arrival exists for today', surname, surname || 'none left: copy src/hotel again');
  if (surname && !SKIP.has('1')) {
    const page = await newPage({ time: 'day', lang: 'en' });
    await page.mouse.click(640, 400);
    await screen(page, 'home');
    await page.locator('.tile', { hasText: 'Check in' }).click();
    await screen(page, 'ci-find');
    await page.fill('.input-row-wrap .input', surname);
    await tapText(page, 'Search');
    await page.waitForSelector('.ocard');
    ok('check-in: booking found', await page.locator('.ocard', { hasText: surname }).count() > 0);
    await page.locator('.ocard', { hasText: surname }).first().click();
    await screen(page, 'ci-doc');
    await page.locator('.ocard', { hasText: 'Passport' }).click();
    await page.waitForSelector('h1:has-text("Is this you?")', { timeout: 15000 });
    ok('check-in: sample document read', (await page.locator('.facts').innerText()).toLowerCase().includes(surname.toLowerCase()));
    await shot(page, 'checkin-doc');
    await tapText(page, 'That’s me');
    await screen(page, 'ci-form');
    await page.locator('.fr.input-row .input').first().fill('Basel');
    await tapText(page, 'Continue');
    await screen(page, 'ci-notice');
    const notice = await page.locator('.work').innerText();
    ok('check-in: plain notice shown, the privacy notice one tap away', /no\s+photo/i.test(notice) && /privacy/i.test(notice) && await page.locator('.pv-row button').count() === 1);
    await tapText(page, 'Get my key');
    await screen(page, 'ci-key');
    const room = (await page.locator('.card-num').innerText()).replace(/\s/g, '');
    ok('check-in: key card minted with the room', /^\d{3,4}$/.test(room), 'room ' + room);
    await page.waitForTimeout(3500);
    await shot(page, 'checkin-key');
    await tapText(page, 'Ask Hemy something');
    await screen(page, 'ask');
    await tapText(page, 'Wi-Fi');
    await page.waitForSelector('.ask-msg.hemy:not(.thinking) .answer', { timeout: 20000 });
    const ans = await page.locator('.ask-msg.hemy:not(.thinking) .answer').last().innerText();
    ok('check-in: Hemy answers one question', ans.length > 10, ans.slice(0, 60));
    await tapText(page, 'Done');
    await screen(page, 'attract');
    ok('check-in: back to attract, state wiped', await page.evaluate(() => !window.__hemy.st.ci));
    await page.close();
  }

  // ------------------------------------------------------------------ 2. lost key, true answers: a key (FULL or LIMITED)
  // The backend draws the questions at random; FULL needs about 10 bits, so low-information questions can end LIMITED.
  // Rooms are tried until one ends FULL (at most three); every run must issue a key.
  const outcomes = [];
  for (const room of SKIP.has('2') ? [] : ['104', '105', '101']) {
    await post('/api/staff/reset', { room, templates: true, key: true });
    const page = await newPage({ time: 'night', lang: 'en' });
    await page.mouse.click(640, 400);
    await screen(page, 'home');
    if (!outcomes.length) ok('night home: Lost key is first and lit', await page.evaluate(() => { const t = document.querySelector('.tiles .tile'); return t.classList.contains('lit-night') && /Lost key/.test(t.textContent); }));
    await page.locator('.tile', { hasText: 'Lost key' }).click();
    await screen(page, 'lk-room');
    await keypad(page, room);
    await screen(page, 'lk-question', 20000);
    if (!outcomes.length) await shot(page, 'lostkey-q1');
    const out = await answerAll(page, 'true', room);
    const title = out === 'lk-key' ? await page.locator('h1').innerText() : '';
    const full = /until 11:00|11:00/.test(out === 'lk-key' ? await page.locator('.card-num').innerText() : '');
    outcomes.push(`${room}: ${out === 'lk-key' ? (full ? 'FULL' : 'LIMITED') : out}`);
    ok(`lost key room ${room} (true answers): key issued`, out === 'lk-key', `${out}: ${title}`);
    if (out === 'lk-key') {
      await page.waitForTimeout(4200);
      const text = await page.evaluate(() => document.body.innerText);
      ok(`lost key room ${room}: room number masked on the result`, !text.includes(room));
      ok(`lost key room ${room}: card shows a time`, /\d{2}:\d{2}/.test(await page.locator('.card-num').innerText()));
      await shot(page, full ? 'lostkey-full' : 'lostkey-limited');
      const door = await (await fetch(BASE + 'api/door/' + room)).json();
      ok(`lost key room ${room}: the door opens`, door.state === 'open', JSON.stringify(door));
    }
    await page.close();
    await post('/api/staff/reset', { room, templates: true, key: true });
    if (full) break;
  }
  info('lost key outcomes with true answers', outcomes.join(', '));

  // ------------------------------------------------------------------ 3. lost key, typed answer then "I don't know" (HUMAN expected)
  await post('/api/staff/reset', { room: '102', templates: true, key: true });
  if (!SKIP.has('3')) {
    const page = await newPage({ time: 'night', lang: 'en' });
    await page.mouse.click(640, 400);
    await screen(page, 'home');
    await page.locator('.tile', { hasText: 'Lost key' }).click();
    await screen(page, 'lk-room');
    await keypad(page, '102');
    await screen(page, 'lk-question', 20000);
    await page.waitForFunction(() => window.__hemy.st.lk.q && !window.__hemy.st.lk.busy);
    const q = await page.evaluate(() => window.__hemy.st.lk.q);
    const tr = truth(q.sid);
    const label = q.options.find((o) => o.id === (tr.true_ids[0] || 'a')).label;
    await tapText(page, 'Type my answer');
    await page.waitForSelector('.sheet .input');
    await page.fill('.sheet .input', label);
    await shot(page, 'lostkey-type');
    await page.locator('.sheet button', { hasText: 'Send' }).click();
    // the backend either takes it, asks "Did you mean ...?", or asks again with a hint
    const r = await Promise.race([
      page.waitForSelector('.confirm-h', { timeout: 20000 }).then(() => 'confirm'),
      page.waitForFunction((n) => { const s = window.__hemy.st.lk; return s && s.q && (s.q.n > n || s.q.retry) && !s.busy; }, q.n, { timeout: 20000 }).then(() => 'next'),
      page.waitForSelector('#stage > [data-screen="lk-human"]', { timeout: 20000 }).then(() => 'human'),
    ]);
    ok('lost key: typed answer handled', r !== 'human', r);
    if (r === 'confirm') { await shot(page, 'lostkey-confirm'); await page.locator('.sheet button', { hasText: 'Yes' }).click(); }
    const out = await answerAll(page, 'dk', '102');
    ok('lost key ("I don\'t know"): calm hand-over', out === 'lk-human', out);
    if (out === 'lk-human') {
      await page.waitForTimeout(1500);
      const text = (await page.locator('.work').innerText()).replace(/\s+/g, ' ');
      const cold = /wrong answer|failed|denied|rejected|verification|suspicious|on duty all night/i.test(text);
      if (await page.locator('.call').count()) {
        // the night call (server with night_call): Hemy has alerted the manager; the number comes with the fallback
        ok('hand-over (night call): the guest is asked to stay, the manager alerted, no cold no', /stay here with me/.test(text) && /alerted the manager|has your request/.test(text) && !cold, text.replace(/\s+/g, ' ').slice(0, 120));
      } else {
        ok('hand-over: night number shown, no cold no', text.includes('+41 61 555 01 23') && !cold);
      }
      await shot(page, 'lostkey-human');
    }
    await page.close();
  }

  // ------------------------------------------------------------------ 4. leak check: right, wrong and "I don't know" look the same
  if (!SKIP.has('4')) {
    const frames = {};
    const timings = {};
    for (const kind of ['right', 'wrong', 'dk']) {
      await post('/api/staff/reset', {});
      await post('/api/staff/reset', { room: '201', templates: true, key: true });
      const page = await newPage({ time: 'night', lang: 'en' });
      await page.mouse.click(640, 400);
      await screen(page, 'home');
      await page.locator('.tile', { hasText: 'Lost key' }).click();
      await screen(page, 'lk-room');
      await keypad(page, '201');
      await screen(page, 'lk-question', 20000);
      await page.waitForFunction(() => window.__hemy.st.lk.q && !window.__hemy.st.lk.busy);
      await page.waitForTimeout(1500);   // entrance finished
      const q = await page.evaluate(() => window.__hemy.st.lk.q);
      const tr = truth(q.sid);
      const id = kind === 'dk' ? 'dk' : kind === 'right' ? tr.true_ids[0] : tr.ids.find((x) => tr.true_ids.indexOf(x) < 0);
      const label = q.options.find((o) => o.id === id).label;
      const t0 = Date.now();
      await page.locator('.qblock .opt').filter({ hasText: new RegExp('^\\s*' + label.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '\\s*$') }).first().click();
      await page.waitForTimeout(850);   // "One moment." has risen (660 ms) and the next question is not dealt before 1100 ms
      frames[kind] = await page.screenshot({ mask: [page.locator('#hemy')] });
      await page.waitForFunction((n) => { const s = window.__hemy.st; return (s.lk && s.lk.q && s.lk.q.n > n && !s.lk.busy) || s.screen === 'lk-key' || s.screen === 'lk-human'; }, q.n, { timeout: 20000 });
      timings[kind] = Date.now() - t0;
      await tapText(page, 'Alert the manager').catch(() => {});
      await page.close();
    }
    ok('leak check: the frame after a right, a wrong and an "I don\'t know" answer is identical',
      frames.right.equals(frames.wrong) && frames.right.equals(frames.dk),
      `right=wrong ${frames.right.equals(frames.wrong)}, right=dk ${frames.right.equals(frames.dk)}`);
    const tv = Object.values(timings);
    ok('leak check: time to the next question does not depend on the answer (spread < 400 ms)', Math.max(...tv) - Math.min(...tv) < 400, JSON.stringify(timings));
    if (OUT) for (const k of Object.keys(frames)) fs.writeFileSync(`${OUT}/e2e-leak-${k}.png`, frames[k]);
    await post('/api/staff/reset', {});
  }

  // ------------------------------------------------------------------ 5. book a table, then breakfast and check-out
  if (!SKIP.has('5')) {
    const page = await newPage({ time: 'day', lang: 'en' });
    await page.mouse.click(640, 400);
    await screen(page, 'home');
    await page.locator('.tile', { hasText: 'Book' }).click();
    await screen(page, 'book');
    await page.locator('.kinds .ocard', { hasText: 'table' }).click();
    await page.waitForSelector('.times .key');
    await page.locator('.times .key').nth(2).click();
    await page.waitForSelector('.pad');
    await keypad(page, '103');
    await page.waitForSelector('h1:has-text("Booked.")', { timeout: 15000 });
    const conf = await page.locator('.work .lead').innerText();
    ok('book: a table booked through the backend', conf.length > 5 && !/couldn/.test(conf), conf);
    await shot(page, 'book-done');
    await tapText(page, 'Done');
    await screen(page, 'attract');
    await page.mouse.click(640, 400);
    await screen(page, 'home');
    await page.locator('.tile', { hasText: 'Breakfast' }).click();
    await screen(page, 'breakfast');
    ok('breakfast: the hours are shown', /\d{2}:\d{2}/.test(await page.locator('.bf-times').innerText()));
    await tapText(page, 'Done');
    await screen(page, 'home');
    await page.locator('.tile', { hasText: 'Check out' }).click();
    await screen(page, 'checkout');
    const co = await page.locator('.facts').innerText();
    ok('check-out: key card in the box, bill by e-mail', /box/.test(co) && /e.mail/i.test(co));
    await page.close();
  }

  // ------------------------------------------------------------------ 6. idle: back to attract, the open session cancelled and wiped
  if (!SKIP.has('6')) {
    await post('/api/staff/reset', { room: '105', templates: true, key: true });
    const IDLE = 8;   // seconds (?idle=8 replaces the 60 s / 90 s limits)
    const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
    page.on('pageerror', (e) => errors.push(String(e)));
    await page.goto(BASE + `?idle=${IDLE}&time=night&lang=en`);
    await page.waitForSelector('[data-screen="attract"]');
    await page.mouse.click(640, 400);
    await screen(page, 'home');
    const t0 = Date.now();
    const back = await screen(page, 'attract', (IDLE + 6) * 1000).then(() => true, () => false);
    ok('idle: home returns to attract by itself', back, `${((Date.now() - t0) / 1000).toFixed(1)} s`);
    await page.mouse.click(640, 400);
    await screen(page, 'home');
    await page.locator('.tile', { hasText: 'Lost key' }).click();
    await screen(page, 'lk-room');
    await keypad(page, '105');
    await screen(page, 'lk-question', 20000);
    await page.waitForFunction(() => window.__hemy.st.lk && window.__hemy.st.lk.sid, null, { timeout: 20000 });   // the screen comes before the session
    const sid = await page.evaluate(() => window.__hemy.st.lk.sid);
    const left = await screen(page, 'attract', (IDLE + 8) * 1000).then(() => true, () => false);
    const wiped = await page.evaluate(() => !window.__hemy.st.lk && !window.__hemy.st.digits.length && !window.__hemy.st.ci);
    await page.waitForTimeout(1500);   // the cancel request
    const out = outcome(sid);
    ok('idle: a lost-key session left open is cancelled, the kiosk state wiped', left && wiped && out.outcome === 'CANCELLED',
      `back ${left}, wiped ${wiped}, outcome ${out.outcome}`);
    await page.close();
    await post('/api/staff/reset', { room: '105', templates: true, key: true });
  }

  // ------------------------------------------------------------------ 7. K1: the check-in id never outlives its guest
  // Walk-in check-ins on the real backend, at the real idle limits (no test switch in the address). Every request the
  // page sends is recorded: after a wipe, none may carry the previous guest's id.
  if (!SKIP.has('7')) {
    async function walkinToKey(page, first) {
      await page.mouse.click(640, 400);
      await screen(page, 'home');
      await page.locator('.tile', { hasText: 'Check in' }).click();
      await screen(page, 'ci-find');
      await tapText(page, 'I have no booking');
      await screen(page, 'ci-walkin');
      await page.fill('.walk-name .input', first);
      await tapText(page, 'Continue');
      await screen(page, 'ci-doc', 20000);
      await page.locator('.ocard', { hasText: 'Passport' }).click();
      await page.waitForSelector('h1:has-text("Is this you?")', { timeout: 15000 });
      await tapText(page, 'That’s me');
      await screen(page, 'ci-form');
      await page.locator('.fr.input-row .input').first().fill('Basel');
      await tapText(page, 'Continue');
      await screen(page, 'ci-notice');
      await tapText(page, 'Get my key');
      await screen(page, 'ci-key', 20000);
      return page.evaluate(() => window.__hemy.st.ci && window.__hemy.st.ci.cid);
    }
    // the Ask conversation (ask.js): wait for one more answer of Hemy than before (the older ones stay in the log)
    const askOnce = async (page, text) => {
      const n = await page.locator('.ask-msg.hemy:not(.thinking)').count();
      await page.fill('.ask-input', text);
      await page.locator('.ask-send').click();
      await page.waitForFunction((k) => document.querySelectorAll('.ask-msg.hemy:not(.thinking)').length > k && !document.querySelector('.ask-msg.thinking'), n, { timeout: 20000 });
    };
    const page = await rawPage({ time: 'day', lang: 'en' });
    const reqs = recordRequests(page);
    // (a) the guest walks away from the key screen
    const cidA = await walkinToKey(page, 'Probe');
    ok('K1: a walk-in check-in reaches the key screen with its check-in id', !!cidA);
    let t0 = Date.now();
    const goneA = await screen(page, 'attract', 34000).then(() => true, () => false);
    const sA = (Date.now() - t0) / 1000;
    ok('K1: the key screen, left untouched, returns to the start after about 20 s (60 s before)', goneA && sA > 14 && sA < 28, `${sA.toFixed(1)} s`);
    ok('K1: the check-in id is forgotten with it', await page.evaluate(() => !window.__hemy.st.ci));
    const wipeA = Date.now();
    // (b) the next guest checks in and asks two things from the key screen: only the first carries the id
    const cidB = await walkinToKey(page, 'Muster');
    await tapText(page, 'Ask Hemy something');
    await screen(page, 'ask');
    const n0 = reqs.length;
    await askOnce(page, 'What is the Wi-Fi password?');
    await askOnce(page, 'When is breakfast?');
    const asks = reqs.slice(n0).filter((r) => /\/api\/assistant\/ask$/.test(r.url)).map((r) => JSON.parse(r.body || '{}'));
    // (Saturday's contract: an Ask body's via is 'text' | 'voice'; context says checkin; the second carries the first as history)
    ok('K1: from the key screen, the first question carries the check-in id and the second does not',
      asks.length === 2 && asks[0].cid === cidB && asks[0].context === 'checkin' && asks[0].via === 'text' && !asks[1].cid && asks[1].via === 'text'
        && Array.isArray(asks[1].history) && asks[1].history.length === 1,
      JSON.stringify(asks.map((a) => ({ cid: a.cid ? 'set' : null, via: a.via, context: a.context, history: (a.history || []).length }))));
    // (c) ... and walks away from the Ask screen
    t0 = Date.now();
    const goneC = await screen(page, 'attract', 44000).then(() => true, () => false);
    const sC = (Date.now() - t0) / 1000;
    ok('K1: the Ask screen opened from the key screen, left untouched, returns to the start after about 30 s (90 s before)', goneC && sC > 24 && sC < 38, `${sC.toFixed(1)} s`);
    ok('K1: the check-in id is forgotten with it', await page.evaluate(() => !window.__hemy.st.ci));
    // (d) the person after them asks Hemy something in the lobby
    const n1 = reqs.length;
    await page.mouse.click(640, 400);
    await screen(page, 'home');
    await page.locator('.tile', { hasText: 'Ask Hemy' }).click();
    await screen(page, 'ask');
    await askOnce(page, 'Is there parking?');
    const leakA = reqs.filter((r) => r.at >= wipeA && (r.url + r.body).includes(cidA)).length;
    const leakB = reqs.slice(n1).filter((r) => (r.url + r.body).includes(cidB)).length;
    ok('K1: nothing the next person does is sent with the previous guest\'s check-in id',
      leakA === 0 && leakB === 0 && reqs.slice(n1).some((r) => /\/api\/assistant\/ask$/.test(r.url)), `after the first wipe ${leakA}, after the second ${leakB}`);
    await page.close();
  }

  // ------------------------------------------------------------------ 8. the night call and the character hooks, on the mock layer
  if (!SKIP.has('8')) {
    const mockPage = async (q) => {
      const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
      page.on('pageerror', (e) => errors.push(String(e)));
      page.on('console', (m) => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errors.push(m.text()); });
      await page.goto(BASE + '?' + new URLSearchParams(Object.assign({ mock: '1', fast: '1', time: 'night', lang: 'en' }, q)));
      await page.waitForSelector('#stage > .screen');
      await page.waitForFunction(() => window.__hemy && window.__hemy.hemy);
      return page;
    };
    const toQuestion = async (page) => {
      await page.mouse.click(640, 400);
      await screen(page, 'home');
      await page.locator('.tile', { hasText: 'Lost key' }).click();
      await screen(page, 'lk-room');
      await keypad(page, '215');
      await screen(page, 'lk-question', 20000);
      await page.waitForSelector('.qblock:not(.locked) .opt');
    };
    // texts are compared with every kind of space as one plain space (tidy() puts a no-break space before the last word)
    const statusOf = (page) => page.evaluate(() => { const e = document.querySelector('#stage > .screen:last-child .call-status'); return e && e.style.display !== 'none' ? e.textContent.replace(/\s+/g, ' ') : ''; });
    const pollsOf = (page) => page.evaluate(() => Object.values(window.__hemyMock.calls).reduce((n, c) => n + c.polls, 0));
    const textOf = (page) => page.evaluate(() => document.querySelector('#stage > .screen:last-child .work').innerText.replace(/\s+/g, ' '));
    // K5: night falls on the attract screen (the mock's clock runs from 21:59:20; the kiosk syncs it every 60 s)
    const nightFall = await mockPage({ noidle: '1', at: '21:59:20', time: '' });
    const nightFallAt = Date.now();
    const awakeBefore = await nightFall.evaluate(() => window.__hemy.hemy.state);

    // (a) the guest taps "Alert the manager"; the manager looks, then releases the key
    {
      const page = await mockPage({ noidle: '1', call: 'key', callat: '4400' });
      await toQuestion(page);
      await tapText(page, 'Alert the manager');
      await screen(page, 'lk-human');
      await page.waitForSelector('.call-status.live');
      await page.waitForTimeout(700);   // the entrance
      const s1 = await statusOf(page);
      const face1 = await page.evaluate(() => window.__hemy.hemy.state);
      const seen = await page.waitForFunction(() => /has your request/.test(((document.querySelector('.call-status') || {}).textContent || '').replace(/\s+/g, ' ')), null, { timeout: 8000 }).then(() => true, () => false);
      await screen(page, 'lk-key', 12000);
      await page.waitForTimeout(4200);   // the card is minted, then the rows come in
      const h1 = (await page.locator('#stage > .screen:last-child h1').innerText()).replace(/\s+/g, ' ');
      const body = await textOf(page);
      ok('night call: the button alerts the manager, the guest is asked to stay, Hemy listens', /alerted the manager/.test(s1) && face1 === 'listen', `${s1} / ${face1}`);
      ok('night call: the status line follows the manager (seen)', seen);
      ok('night call: a released key goes to the key screen, valid until 07:00, with the morning note', /released your key/.test(h1) && /07:00/.test(body) && /ID at the desk|reception/i.test(body), `${h1} | ${body.replace(/\s+/g, ' ').slice(0, 200)} | ${await page.evaluate(() => document.visibilityState)}`);
      const p1 = await pollsOf(page);
      await page.waitForTimeout(4500);
      ok('night call: after the key the poll stops and the call id is forgotten', (await pollsOf(page)) === p1 && await page.evaluate(() => window.__hemy.st.call === null), `polls ${p1}`);
      await page.close();
    }
    // (b) a session the server ended HUMAN ("help" in the result): the manager is coming
    {
      const page = await mockPage({ noidle: '1', screen: 'lk-call-coming' });
      await page.waitForFunction(() => /on the way/.test(document.querySelector('#stage > .screen:last-child h1').textContent.replace(/\s+/g, ' ')), null, { timeout: 8000 }).catch(() => {});
      await page.waitForTimeout(1800);
      const body = await textOf(page);
      const face = await page.evaluate(() => [window.__hemy.hemy.state, window.__hemy.st.screen, window.__hemy.st.call && window.__hemy.st.call.phase, document.visibilityState].join(' '));
      ok('night call: "the manager is on the way", please take a seat; Hemy reassures (never sad)', /on the way/.test(body) && /take a seat in the lobby/.test(body) && /^reassure /.test(face), `${face} | ${body.replace(/\s+/g, ' ').slice(0, 100)}`);
      await page.close();
    }
    // (c) nobody answers: the fallback after wait_s; no idle return while waiting, the normal one after
    {
      const page = await mockPage({ idle: '3', wait: '10', screen: 'lk-call' });
      const t0 = Date.now();
      await screen(page, 'lk-human');
      let sad = false;
      const watch = setInterval(() => page.evaluate(() => window.__hemy.hemy.state).then((s) => { if (s === 'sad') sad = true; }, () => {}), 400);
      await page.waitForTimeout(7000);
      const still = await page.evaluate(() => window.__hemy.st.screen === 'lk-human' && !!document.querySelector('.call-status.live'));
      ok('night call: while it waits (10 s here) the screen does not return to the start (idle 3 s)', still);
      await page.waitForSelector('.call .phone-num', { timeout: 9000 });
      const fb = (Date.now() - t0) / 1000;
      const body = await textOf(page);
      ok('night call: nobody answers: the fallback (reception phone, night number) after wait_s', /phone at the reception/.test(body) && body.includes('+41 61 555 01 23') && /stays open/.test(body) && fb > 8.5 && fb < 14, `${fb.toFixed(1)} s`);
      ok('night call: no text claims a voice link or "on duty all night"', !/on duty all night|sees you|video|speak with|talk to/i.test(body));
      const back = await screen(page, 'attract', 8000).then(() => true, () => false);
      clearInterval(watch);
      ok('night call: after the fallback the normal idle return applies; Hemy was never sad', back && !sad, `back ${back}, sad ${sad}`);
      await page.close();
    }
    // (d) the poll fails three times in a row: the fallback
    {
      const page = await mockPage({ noidle: '1', screen: 'lk-call-fallback' });
      const fbk = await page.waitForSelector('.call .phone-num', { timeout: 10000 }).then(() => true, () => false);
      ok('night call: three failed polls in a row give the fallback', fbk && (await pollsOf(page)) >= 3, `polls ${await pollsOf(page)}`);
      await page.close();
    }
    // (e) leaving stops the poll and forgets the call id
    {
      const page = await mockPage({ noidle: '1', screen: 'lk-call' });
      await page.waitForSelector('.call-status.live');
      await page.waitForTimeout(2500);
      await tapText(page, 'Back to start');
      await screen(page, 'attract');
      const p1 = await pollsOf(page);
      await page.waitForTimeout(4500);
      ok('night call: "Back to start" stops the poll and forgets the call id', (await pollsOf(page)) === p1 && await page.evaluate(() => window.__hemy.st.call === null), `polls ${p1}`);
      await page.close();
    }
    // (f) a server without the night call: this evening's screen, worded right
    {
      const page = await mockPage({ noidle: '1', nocall: '1' });
      await toQuestion(page);
      await tapText(page, 'Alert the manager');
      await screen(page, 'lk-human');
      await page.waitForTimeout(900);
      const body = await textOf(page);
      ok('no night call: the reception phone and the night number, "on call", not "on duty all night"', !(await page.locator('.call').count()) && body.includes('+41 61 555 01 23') && /on call/.test(body) && !/on duty all night/i.test(body));
      await page.close();
    }
    // (g) K1 on the mock: one question and one request with the check-in id, the next ones without
    {
      const page = await mockPage({ noidle: '1', time: 'day', screen: 'ci-key' });
      await screen(page, 'ci-key');
      await page.waitForTimeout(1500);
      await tapText(page, 'Ask Hemy something');
      await screen(page, 'ask');
      for (let i = 0; i < 2; i++) {
        await page.fill('.ask-input', 'Can you order a taxi?');
        await page.locator('.ask-send').click();
        await page.waitForSelector('.acts button', { timeout: 8000 });
        await page.locator('.acts button').first().click();
        // the taxi has a time: the request form asks for it (the room is known from the check-in)
        await page.waitForSelector('.ask-sheet .ask-time:not([disabled])', { timeout: 8000 });
        await page.locator('.ask-sheet .ask-time:not([disabled])').first().click();
        await page.waitForFunction((k) => document.querySelectorAll('.confirmation').length > k, i, { timeout: 8000 });
      }
      // an Ask body's via is 'text' | 'voice' (Saturday's contract); a request's via stays 'checkin' | 'lobby'
      const log = await page.evaluate(() => window.__hemyMock.log.filter((x) => /assistant\/(ask|request)$/.test(x.path)).map((x) => [x.path.split('/').pop(), x.body.cid ? 'cid' : 'none', x.body.via]));
      const want = JSON.stringify([['ask', 'cid', 'text'], ['request', 'cid', 'checkin'], ['ask', 'none', 'text'], ['request', 'none', 'lobby']]);
      ok('K1 (mock): one question and one request carry the check-in id, the next ones do not', JSON.stringify(log) === want, JSON.stringify(log));
      await tapText(page, 'Done');
      await screen(page, 'attract');
      ok('K1 (mock): "Done" forgets the check-in id', await page.evaluate(() => !window.__hemy.st.ci));
      // K5: a screen change ends Hemy's talking mouth (show() clears the timer that would have closed it)
      await page.mouse.click(640, 400);
      await screen(page, 'home');
      await page.locator('.tile', { hasText: 'Ask Hemy' }).click();
      await screen(page, 'ask');
      await page.fill('.ask-input', 'What is the Wi-Fi password?');
      await page.locator('.ask-send').click();
      await page.waitForSelector('.ask-area .answer:not(.soft)');
      const talkNow = await page.evaluate(() => !!document.querySelector('#hemy .hm-speaking, #hemy .is-speaking'));
      await tapText(page, 'Done');   // the conversation's "Done" (the old view's "Back")
      await screen(page, 'home');
      await page.waitForTimeout(1500);
      const talking = await page.evaluate(() => !!document.querySelector('#hemy .hm-speaking, #hemy .is-speaking') || window.__hemy.hemy.state === 'talk');
      ok('K5: the talking mouth does not stay on after a screen change', talkNow && !talking, `talking at the answer ${talkNow}, after Back ${talking}`);
      await page.close();
    }
    // (h) K5: the same gesture for a readable and an unreadable typed answer (no "confused"); K3: the hint line
    {
      const page = await mockPage({ noidle: '1' });
      await toQuestion(page);
      const hint = await page.locator('.dk-hint').innerText().catch(() => '');
      ok('K3: the question screen asks for "I don\'t know" rather than a guess', /I don’t know/.test(hint), hint);
      await page.evaluate(() => { const hm = window.__hemy.hemy; const play = hm.play.bind(hm); window.__plays = []; hm.play = (n) => { window.__plays.push(n); return play(n); }; });
      await tapText(page, 'Type my answer');
      await page.waitForSelector('.sheet .input');
      await page.fill('.sheet .input', 'zzqx');
      await page.locator('.sheet button', { hasText: 'Send' }).click();
      await page.waitForFunction(() => { const s = window.__hemy.st.lk; return s && s.q && s.q.retry && !s.busy; }, null, { timeout: 8000 }).catch(() => {});
      await page.waitForTimeout(1200);
      const plays = await page.evaluate(() => window.__plays);
      ok('K5: an unreadable typed answer plays no "confused"', plays.indexOf('confused') < 0, JSON.stringify(plays));
      await page.close();
    }
    // (i) K5: the breakfast screen winks once ("see you at breakfast")
    {
      const page = await mockPage({ noidle: '1', time: 'day' });
      await page.evaluate(() => { const hm = window.__hemy.hemy; const play = hm.play.bind(hm); window.__plays = []; hm.play = (n) => { window.__plays.push(n); return play(n); }; });
      await page.mouse.click(640, 400);
      await screen(page, 'home');
      await page.locator('.tile', { hasText: 'Breakfast' }).click();
      await screen(page, 'breakfast');
      await page.waitForTimeout(1600);
      ok('K5: the breakfast screen winks', (await page.evaluate(() => window.__plays)).indexOf('wink') >= 0);
      await page.close();
    }
    // (k) K5: by day the desk-help screen shows the empathy face for a moment, then calm (it used to be replaced at once)
    {
      const page = await mockPage({ noidle: '1', time: 'day', screen: 'desk-help' });
      const seen = [];
      for (let i = 0; i < 30; i++) { seen.push(await page.evaluate(() => window.__hemy.hemy.state)); await page.waitForTimeout(100); }
      const sadFor = seen.filter((x) => x === 'sad').length;
      ok('K5: desk-help by day: the sad face stays about 1.6 s, then reassure', sadFor >= 8 && seen[seen.length - 1] === 'reassure', `sad in ${sadFor} of 30 samples (100 ms), last ${seen[seen.length - 1]}`);
      await page.close();
    }
    // (j) K6: the privacy notice is readable on the kiosk, in four languages, without scrolling; Back closes it
    {
      const res = [];
      for (const [lang, label] of [['en', 'Privacy notice'], ['de', 'Datenschutz'], ['fr', 'Vos données'], ['it', 'Privacy']]) {
        for (const vp of [[1280, 800], [1920, 1200]]) {
          const page = await mockPage({ noidle: '1', time: 'day', lang, screen: 'ci-notice' });
          await page.setViewportSize({ width: vp[0], height: vp[1] });
          await screen(page, 'ci-notice');
          await page.waitForTimeout(900);
          await page.locator('.pv-row button', { hasText: label }).click();
          await page.waitForSelector('.pv-sheet');
          await page.waitForTimeout(500);
          const r = await page.evaluate(() => { const sh = document.querySelector('.pv-sheet'); return { fits: sh.scrollHeight <= sh.clientHeight + 1, rows: sh.querySelectorAll('.fr').length, num: sh.textContent.includes('+41\u00a061\u00a0555\u00a001\u00a023'), lang: sh.getAttribute('lang'), hemy: getComputedStyle(document.getElementById('hemy')).opacity }; });
          await page.locator('.pv-sheet .pv-top button').click();
          const closed = await page.evaluate(() => !document.querySelector('.pv-sheet') && !document.querySelector('.pv-open') && getComputedStyle(document.getElementById('hemy')).opacity !== '0');
          res.push(`${lang} ${vp[0]}: ${r.fits && r.rows === 5 && r.num && r.lang === lang && r.hemy === '0' && closed ? 'ok' : JSON.stringify(r) + ' closed ' + closed}`);
          await page.close();
        }
      }
      ok('K6: the privacy notice opens on the notice screen in en/de/fr/it, fits without scrolling, Back closes it', res.every((x) => /: ok$/.test(x)), res.filter((x) => !/: ok$/.test(x)).join('; '));
    }
    // K5: night fell on the attract screen: Hemy sleeps
    const left = 66000 - (Date.now() - nightFallAt);
    if (left > 0) await nightFall.waitForTimeout(left);
    const after = await nightFall.evaluate(() => [window.__hemy.hemy.state, document.documentElement.dataset.time, window.__hemy.st.screen]);
    ok('K5: when night falls on the attract screen, Hemy falls asleep', awakeBefore !== 'sleep' && after[0] === 'sleep' && after[1] === 'night' && after[2] === 'attract', `${awakeBefore} -> ${after.join(', ')}`);
    await nightFall.close();
  }

  // ------------------------------------------------------------------ 9. K2: no test switches when the server says so
  if (!SKIP.has('9')) {
    const withHealth = async (patch, q) => {
      const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
      const errs = [];
      page.on('pageerror', (e) => errs.push(String(e)));
      await page.route('**/api/health', async (route) => {
        if (patch === 'down') { await route.abort(); return; }
        const r = await route.fetch();
        const j = await r.json();
        await route.fulfill({ response: r, json: Object.assign(j, patch) });
      });
      await page.goto(BASE + '?' + new URLSearchParams(q));
      await page.waitForSelector('#stage > .screen', { timeout: 20000 });
      await page.waitForTimeout(1500);
      return { page, errs };
    };
    const q = { mock: '1', fast: '1', noidle: '1', idle: '3', screen: 'lk-call', time: 'day', lang: 'en' };
    {
      const { page, errs } = await withHealth({ test_switches: false }, q);
      const st = await page.evaluate(() => ({ badge: !!document.getElementById('mock-badge'), hemy: typeof window.__hemy, screen: document.querySelector('#stage > .screen:last-child').dataset.screen }));
      ok('K2: test_switches false: ?mock and &screen are ignored, window.__hemy is not there', !st.badge && st.hemy === 'undefined' && st.screen === 'attract', JSON.stringify(st));
      await page.mouse.click(640, 400);
      await page.waitForSelector('#stage > [data-screen="home"]');
      await page.waitForTimeout(6000);
      const home = await page.evaluate(() => document.querySelector('#stage > .screen:last-child').dataset.screen);
      ok('K2: test_switches false: ?idle=3 is ignored (home stays after 6 s)', home === 'home' && !errs.length, home + (errs.length ? ' ' + errs[0] : ''));
      await page.close();
    }
    {
      const { page } = await withHealth({ test_switches: true }, Object.assign({}, q, { screen: 'home' }));
      const st = await page.evaluate(() => ({ badge: !!document.getElementById('mock-badge'), hemy: typeof window.__hemy }));
      ok('K2: test_switches true (or missing, as in sections 1-8): the switches work as before', st.badge && st.hemy === 'object', JSON.stringify(st));
      await page.close();
    }
    {
      const { page } = await withHealth('down', q);
      const st = await page.evaluate(() => ({ badge: !!document.getElementById('mock-badge'), hemy: typeof window.__hemy }));
      ok('K2: no health answer at all: no switches (fail closed), the start screen still comes', !st.badge && st.hemy === 'undefined', JSON.stringify(st));
      await page.close();
    }
  }

  // ------------------------------------------------------------------ 10. K6: a closed tab cancels its lost-key session at once
  if (!SKIP.has('10')) {
    // The page gets its own browser context that stays open after the tab closes (as a browser does): closing the
    // last page of a Playwright context tears its network down before the page's last request can leave.
    const start = async (room) => {
      await post('/api/staff/reset', { room, templates: true, key: true });
      const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
      const page = await ctx.newPage();
      page.on('pageerror', (e) => errors.push(String(e)));
      page.on('close', () => setTimeout(() => ctx.close().catch(() => {}), 3000));
      await page.goto(BASE + '?' + new URLSearchParams({ noidle: '1', time: 'night', lang: 'en' }));
      await page.waitForSelector('[data-screen="attract"]');
      await page.mouse.click(640, 400);
      await screen(page, 'home');
      await page.locator('.tile', { hasText: 'Lost key' }).click();
      await screen(page, 'lk-room');
      await keypad(page, room);
      await screen(page, 'lk-question', 20000);
      await page.waitForFunction(() => window.__hemy.st.lk && window.__hemy.st.lk.sid && window.__hemy.st.lk.q, null, { timeout: 20000 });
      return { page, sid: await page.evaluate(() => window.__hemy.st.lk.sid) };
    };
    {
      const { page, sid } = await start('106');
      await page.close({ runBeforeUnload: true });
      await new Promise((r) => setTimeout(r, 1500));
      const out = outcome(sid);
      ok('K6: closing the tab cancels the open lost-key session at once', out.outcome === 'CANCELLED', JSON.stringify(out));
    }
    {
      const { page, sid } = await start('106');
      await page.keyboard.press('F5');   // marks a keyboard reload (headless Chromium does not reload on F5 itself)
      await page.reload();
      await screen(page, 'lk-question', 20000);
      const same = await page.waitForFunction((s) => window.__hemy && window.__hemy.st.lk && window.__hemy.st.lk.sid === s, sid, { timeout: 10000 }).then(() => true, () => false);
      const out = outcome(sid);
      ok('K6: a reload by keyboard (F5) keeps the session and resumes it', same && out.outcome !== 'CANCELLED', JSON.stringify(out));
      await tapText(page, 'Alert the manager').catch(() => {});
      await page.close();
    }
    {
      // the trade-off, pinned: any other reload cannot be told from a close, so it cancels and starts afresh
      const { page, sid } = await start('106');
      await page.reload();
      await page.waitForSelector('#stage > [data-screen="attract"]', { timeout: 20000 });
      await page.waitForTimeout(1000);
      const out = outcome(sid);
      ok('K6: a reload by other means (no key) counts as leaving: the session is cancelled, the start screen comes', out.outcome === 'CANCELLED', JSON.stringify(out));
      await page.close();
    }
    await post('/api/staff/reset', { room: '106', templates: true, key: true });
  }
  // ------------------------------------------------------------------ 11. wave 2 on the mock layer (docs/night/WAVE2.md 9.3)
  // The kiosk's fake voice object (mock.js createFakeVoice) plays voice.js's events; &mockvoice= scripts the turns.
  if (!SKIP.has('11')) {
    const w2page = async (q, vp, init) => {
      const page = await browser.newPage({ viewport: vp || { width: 1280, height: 800 } });
      page.on('pageerror', (e) => errors.push(String(e)));
      page.on('console', (m) => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errors.push(m.text()); });
      if (init) await page.addInitScript(init);
      await page.goto(BASE + '?' + new URLSearchParams(Object.assign({ mock: '1', fast: '1', noidle: '1', time: 'day', lang: 'en' }, q)));
      await page.waitForSelector('#stage > .screen', { timeout: 20000 });
      return page;
    };
    const mlog = (page, re) => page.evaluate((s) => window.__hemyMock.log.filter((x) => new RegExp(s).test(x.path)).map((x) => ({ path: x.path, body: x.body })), re);
    const toHome = async (page) => {
      await page.waitForSelector('#stage > [data-screen="attract"]', { timeout: 15000 });
      // the language button: a tap on the screen starts in the language of the greeting shown at that moment (FR-IT 1)
      for (let i = 0; i < 5; i++) {
        await page.waitForTimeout(400);
        await page.locator('#stage > [data-screen="attract"] .a-langs .lang', { hasText: 'English' }).click().catch(() => {});
        if (await page.waitForSelector('#stage > [data-screen="home"]', { timeout: 3000 }).then(() => true, () => false)) break;
      }
      await screen(page, 'home');
    };
    const toRoom = async (page) => {
      await toHome(page);
      await page.locator('.tile', { hasText: 'Lost key' }).click();
      await screen(page, 'lk-room');
      await page.waitForTimeout(600);
    };
    const toQ = async (page, room) => {
      await toRoom(page);
      await keypad(page, room || '215');
      await page.waitForSelector('.qblock:not(.locked) .opt', { timeout: 15000 });
      await page.waitForTimeout(300);
    };
    const said = (page, sel) => page.evaluate((s) => { const e = document.querySelector(s || '.qblock .vx-said'); return e ? e.textContent : ''; }, sel);
    const mics = (page, sel) => page.locator(sel || '#stage > .screen:last-child .mic').count();
    const qid = (page) => page.evaluate(() => window.__hemy.st.lk.q.qid);

    // k-key-size: the key behind Hemy, x1.5 (the old key was 0.424 of the body's width)
    {
      const page = await w2page({ screen: 'home' }, { width: 1920, height: 1200 });
      await page.waitForTimeout(2000);
      const r = await page.evaluate(() => { const k = document.querySelector('#hemy .hm-key-shot > g').getBoundingClientRect(); const b = document.querySelector('#hemy .hm-body').getBoundingClientRect(); return k.width / b.width; });
      ok('k-key-size: the key is 1.5 times as large (key/body width against 0.424 before)', r / 0.424 > 1.45 && r / 0.424 < 1.55, (r / 0.424).toFixed(3));
      const behind = await page.evaluate(() => { const a = document.querySelector('#hemy .hm-accessory'); const b = document.querySelector('#hemy .hm-body'); return !!(a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING); });
      ok('k-key-size: the key stays behind the body', behind);
      await page.close();
    }
    // k-voice-off: no "voice_answers" in health: no microphone anywhere, getUserMedia never called
    {
      const gum = 'window.__gum = 0; if (navigator.mediaDevices) { const o = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices); navigator.mediaDevices.getUserMedia = (c) => { window.__gum++; return o(c); }; }';
      const page = await w2page({ novoice: '1' }, null, gum);
      await toHome(page);
      const home = await mics(page);
      await page.locator('.tile', { hasText: 'Lost key' }).click();
      await screen(page, 'lk-room');
      const room = await mics(page);
      await keypad(page, '215');
      await page.waitForSelector('.qblock:not(.locked) .opt');
      const q = await mics(page);
      ok('k-voice-off: no microphone on home, room and question; getUserMedia never called', home + room + q === 0 && (await page.evaluate(() => window.__gum)) === 0, `${home}/${room}/${q}`);
      await page.close();
    }
    // k-insecure: plain http from another host (no secure context): no microphone, nothing breaks
    {
      // the real voice.js on the real backend (it must offer voice_answers), the page seen as not secure
      const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
      page.on('pageerror', (e) => errors.push(String(e)));
      await page.addInitScript("Object.defineProperty(window, 'isSecureContext', { get: () => false });");
      await page.goto(BASE + '?noidle=1&time=day&lang=en');
      const hv = await (await fetch(BASE + 'api/health')).json();
      await toHome(page);
      await page.waitForTimeout(800);
      const insecure = await mics(page);
      const real = await w2page({ mockvoice: 'nomic' });
      await toQ(real);
      ok('k-insecure: no microphone on a page that is not secure (real voice.js) or without a microphone; the question works', insecure === 0 && (await mics(real)) === 0 && (await real.locator('.qblock .opt').count()) > 3, `voice_answers ${hv.voice_answers}, mics ${insecure}`);
      await page.close(); await real.close();
    }
    // k-spoken-answer: heard -> the 8 s ring (R9, 5 Dec; it was 4 s) -> /answer with the body of a tap
    {
      const page = await w2page({ mockvoice: 'Toblerone' });
      await toQ(page);
      const id = await qid(page);
      await page.click('.qblock .vx-row .mic');
      await page.waitForSelector('.sheet.heard', { timeout: 8000 });
      const t0 = Date.now();
      const head = await page.locator('.sheet.heard h1').innerText();
      await page.waitForFunction((x) => window.__hemyMock.log.some((r) => /\/answer$/.test(r.path) && r.body.qid === x), id, { timeout: 14000 });
      const dt = Date.now() - t0;
      const ans = (await mlog(page, '/answer$')).filter((r) => r.body.qid === id);
      const sp = (await mlog(page, '/spoken$')).filter((r) => r.body.qid === id);
      ok('k-spoken-answer: "I understood" names the option the guest said', /Toblerone/.test(head) && !/right|correct|wrong|falsch|richtig/i.test(head), head);
      ok('k-spoken-answer: after about 8 s the heard option goes to /answer with exactly the keys of a tap', ans.length === 1 && Object.keys(ans[0].body).sort().join() === 'option_id,qid,response_ms' && ans[0].body.option_id === 'a' && dt > 7300 && dt < 9800, `${dt} ms ${JSON.stringify(ans[0] && ans[0].body)}`);
      ok('k-spoken-answer: /spoken got only the question id and the words', sp.length === 1 && Object.keys(sp[0].body).sort().join() === 'qid,text' && sp[0].body.text === 'Toblerone');
      await page.close();
    }
    // k-spoken-yes / k-spoken-no
    {
      const page = await w2page({ mockvoice: 'Rivella' });
      await toQ(page);
      const id = await qid(page);
      await page.click('.qblock .vx-row .mic');
      await page.waitForSelector('.sheet.heard');
      await page.locator('.sheet.heard button', { hasText: /^Yes$/ }).click();
      await page.waitForTimeout(300);
      const ans = (await mlog(page, '/answer$')).filter((r) => r.body.qid === id);
      ok('k-spoken-yes: Yes sends the heard option at once', ans.length === 1 && ans[0].body.option_id === 'b', JSON.stringify(ans));
      await page.close();
    }
    {
      const page = await w2page({ mockvoice: 'Rivella' });
      await toQ(page);
      const id = await qid(page);
      await page.click('.qblock .vx-row .mic');
      await page.waitForSelector('.sheet.heard');
      await tapText(page, 'No, show the answers');
      await page.waitForTimeout(5000);
      const ans = (await mlog(page, '/answer$')).filter((r) => r.body.qid === id);
      const vis = await page.evaluate(() => !document.querySelector('.sheet') && document.querySelectorAll('.qblock .opt').length > 3 && !!document.querySelector('.qblock .vx-row .mic'));
      ok('k-spoken-no: "No" sends nothing; the answers and the microphone are back', ans.length === 0 && vis, JSON.stringify(ans));
      await page.close();
    }
    // k-spoken-twice-none, k-silence
    {
      const page = await w2page({ mockvoice: 'silence;the moon' });
      await toQ(page);
      const id = await qid(page);
      await page.click('.qblock .vx-row .mic');
      await page.waitForFunction(() => /did not hear anything/.test((document.querySelector('.qblock .vx-said') || {}).textContent || ''), null, { timeout: 8000 });
      const sp1 = (await mlog(page, '/spoken$')).filter((r) => r.body.qid === id);
      ok('k-silence: silence sends an empty text to /spoken; Hemy says "I did not hear anything" (the microphone stays)', sp1.length === 1 && sp1[0].body.text === '' && (await mics(page, '.qblock .mic')) === 1, await said(page));
      await page.click('.qblock .vx-row .mic');
      await page.waitForFunction(() => /still didn/.test((document.querySelector('.qblock .vx-said') || {}).textContent || ''), null, { timeout: 8000 });
      const ans = (await mlog(page, '/answer$')).filter((r) => r.body.qid === id);
      ok('k-spoken-twice-none: after the second failure Hemy says so and the microphone stays (R11, T4), nothing answered', (await mics(page, '.qblock .mic')) === 1 && ans.length === 0, await said(page));
      await page.locator('.qblock .opt').first().click();
      await page.waitForFunction((x) => window.__hemy.st.lk.q && window.__hemy.st.lk.q.qid !== x && document.querySelector('.qblock:not(.locked) .opt'), id, { timeout: 10000 });
      ok('k-spoken-twice-none: the next question has the microphone again', (await mics(page, '.qblock .mic')) === 1);
      await page.close();
    }
    // k-voice-offline, k-permission-denied
    {
      const page = await w2page({ mockvoice: 'offline' });
      await toQ(page);
      await page.click('.qblock .vx-row .mic');
      await page.waitForFunction(() => /did not work/.test((document.querySelector('.qblock .vx-said') || {}).textContent || ''), null, { timeout: 8000 });
      ok('k-voice-offline: "That did not work", the microphone stays and can be tapped (R11), the options stay', (await mics(page, '.qblock .mic:not([disabled]):not([data-state="off"])')) === 1 && (await page.locator('.qblock .opt').count()) > 3, await said(page));
      await page.close();
    }
    {
      const page = await w2page({ mockvoice: 'denied' });
      await toQ(page);
      await page.click('.qblock .vx-row .mic');
      await page.waitForFunction(() => /microphone is blocked/.test((document.querySelector('.qblock .vx-hint') || {}).textContent || ''), null, { timeout: 8000 });
      const first = await mics(page, '.qblock .mic[data-state="off"]');
      const id = await qid(page);
      await page.locator('.qblock .opt').first().click();
      await page.waitForFunction((x) => window.__hemy.st.lk.q && window.__hemy.st.lk.q.qid !== x && document.querySelector('.qblock:not(.locked) .opt'), id, { timeout: 10000 });
      const next = await mics(page, '.qblock .mic[data-state="off"]');
      const nextLine = await page.evaluate(() => (document.querySelector('.qblock .vx-hint') || {}).textContent || '');
      await page.evaluate(() => window.__hemy.goAttract(true));
      await toHome(page);
      ok('k-permission-denied: "The microphone is blocked" with how to allow it; the button stays, dimmed, until the visit ends (R11); normal for the next guest', first === 1 && next === 1 && /site settings/.test(nextLine) && (await mics(page, '#stage > .screen:last-child .mic:not([data-state="off"])')) === 1, `${first}/${next} ${nextLine}`);
      await page.close();
    }
    // k-tap-wins: a tap during the recording and after "No" during the ring
    {
      const page = await w2page({ mockvoice: 'Rivella', mockvoicems: '4000' });
      await toQ(page);
      const id = await qid(page);
      await page.click('.qblock .vx-row .mic');
      await page.waitForTimeout(500);
      await page.locator('.qblock .opt', { hasText: 'Salted peanuts' }).click();
      await page.waitForTimeout(5000);
      const sp = (await mlog(page, '/spoken$')).filter((r) => r.body.qid === id);
      const ans = (await mlog(page, '/answer$')).filter((r) => r.body.qid === id);
      ok('k-tap-wins: a tap during the recording answers; the recording is dropped (no /spoken)', sp.length === 0 && ans.length === 1 && ans[0].body.option_id === 'c', JSON.stringify(ans));
      await page.close();
    }
    {
      const page = await w2page({ mockvoice: 'Rivella' });
      await toQ(page);
      const id = await qid(page);
      await page.click('.qblock .vx-row .mic');
      await page.waitForSelector('.sheet.heard');
      await page.waitForTimeout(1500);
      await tapText(page, 'No, show the answers');
      await page.locator('.qblock .opt', { hasText: 'Mineral water' }).click();
      await page.waitForTimeout(4500);
      const ans = (await mlog(page, '/answer$')).filter((r) => r.body.qid === id);
      ok('k-tap-wins: during the ring, No then a tap: only the tapped option is sent', ans.length === 1 && ans[0].body.option_id === 'e', JSON.stringify(ans));
      await page.close();
    }
    // k-room-spoken, k-room-twice-none
    {
      const page = await w2page({ mockvoice: '2 1 4' });
      await toRoom(page);
      await page.click('[data-screen="lk-room"] .vx-row .mic');
      await page.waitForSelector('.sheet.room-heard', { timeout: 8000 });
      const before = (await mlog(page, '/api/lostkey/start$')).length;
      const head = await page.locator('.sheet.room-heard h1').innerText();
      await page.locator('.sheet.room-heard button', { hasText: /^Yes$/ }).click();
      await page.waitForSelector('.qblock:not(.locked) .opt', { timeout: 10000 });
      const st = await mlog(page, '/api/lostkey/start$');
      ok('k-room-spoken: "Room 214: is that right?", nothing sent to /api/lostkey/start before Yes, then room 214', before === 0 && /214/.test(head) && st.length === 1 && st[0].body.room === '214', head);
      await page.close();
    }
    {
      const page = await w2page({ mockvoice: 'the blue one' });
      await toRoom(page);
      await page.click('[data-screen="lk-room"] .vx-row .mic');
      await page.waitForFunction(() => /catch the number/.test((document.querySelector('[data-screen="lk-room"] .vx-said') || {}).textContent || ''), null, { timeout: 8000 });
      await page.click('[data-screen="lk-room"] .vx-row .mic');
      await page.waitForFunction(() => window.__hemyMockVoice.started >= 2 && /catch the number/.test((document.querySelector('[data-screen="lk-room"] .vx-said') || {}).textContent || '') && !document.querySelector('[data-screen="lk-room"] .mic[data-state="sending"]'), null, { timeout: 8000 });
      ok('k-room-twice-none: after two failures Hemy says so again and the microphone stays (R11, T4), nothing started', (await mics(page, '[data-screen="lk-room"] .vx-row .mic')) === 1 && (await mlog(page, '/api/lostkey/start$')).length === 0);
      await page.close();
    }
    // k-walk-away: a recording running, and a heard option on screen: nothing left in the page, memory or storage
    {
      const page = await w2page({ mockvoice: 'Toblerone', mockvoicems: '6000' });
      await toQ(page);
      await page.click('.qblock .vx-row .mic');
      await page.waitForTimeout(600);
      await page.evaluate(() => window.__hemy.goAttract(true));
      await screen(page, 'attract');
      await page.waitForTimeout(6500);
      const s1 = await page.evaluate(() => ({ ended: window.__hemyMockVoice.ended, turn: window.__hemy.vx.turn, obj: !!window.__hemy.vx.obj, spoken: window.__hemyMock.log.filter((r) => /spoken/.test(r.path)).length, store: JSON.stringify(Object.assign({}, sessionStorage)) + JSON.stringify(Object.assign({}, localStorage)) }));
      ok('k-walk-away: a running recording is stopped and dropped (POST end, no /spoken), nothing in storage', s1.ended >= 1 && !s1.turn && !s1.obj && s1.spoken === 0 && !/Toblerone/.test(s1.store), JSON.stringify(s1));
      await page.close();
    }
    {
      const page = await w2page({ mockvoice: 'Toblerone' });
      await toQ(page);
      await page.click('.qblock .vx-row .mic');
      await page.waitForSelector('.sheet.heard');
      await page.evaluate(() => window.__hemy.goAttract(true));
      await screen(page, 'attract');
      await page.waitForTimeout(5000);
      const s2 = await page.evaluate(() => ({ text: document.body.innerText, html: document.body.innerHTML.length, lk: window.__hemy.st.lk, answers: window.__hemyMock.log.filter((r) => /\/answer$/.test(r.path)).length }));
      ok('k-walk-away: the heard option is gone from the page and memory; the ring did not answer', !/Toblerone|understood/.test(s2.text) && !s2.lk && s2.answers === 0, JSON.stringify({ lk: s2.lk, answers: s2.answers }));
      await page.close();
    }
    // k-intent-typed, k-intent-spoken, k-intent-negative (B)
    {
      const page = await w2page({ screen: 'ask' });
      await screen(page, 'ask');
      await page.waitForTimeout(800);
      await page.fill('.ask-input', 'I lost my key');
      await page.keyboard.press('Enter');
      await screen(page, 'lk-room', 10000);
      await page.waitForTimeout(600);
      const t = await page.evaluate(() => document.querySelector('#stage > .screen:last-child').innerText);
      ok('k-intent-typed: "I lost my key" in Ask Hemy starts the lost-key flow at the room number with Hemy\'s line', /help you with your key\./.test(t) && !/tap .Lost key. on the start screen/.test(t), t.slice(0, 80));
      await page.close();
    }
    {
      const page = await w2page({ mockvoice: 'I lost my key' });
      await toHome(page);
      await page.waitForTimeout(500);
      await page.click('.home-vx .mic');
      await screen(page, 'lk-room', 10000);
      const asks = await mlog(page, '/api/assistant/ask$');
      ok('k-intent-spoken: "I lost my key" said on the home screen goes to Ask Hemy and starts the flow', asks.length === 1 && asks[0].body.text === 'I lost my key', JSON.stringify(asks));
      await page.close();
    }
    {
      const page = await w2page({ screen: 'ask' });
      await screen(page, 'ask');
      await page.waitForTimeout(800);
      await page.fill('.ask-input', 'I found a key in the lobby');
      await page.keyboard.press('Enter');
      await page.waitForSelector('.ask-area .answer:not(.soft)', { timeout: 10000 });
      ok('k-intent-negative: "I found a key" gets an answer and stays on Ask', (await page.evaluate(() => document.querySelector('#stage > .screen:last-child').dataset.screen)) === 'ask');
      await page.close();
    }
    // k-open-typed, k-open-spoken, k-open-skip, k-open-timeout, k-open-off (C)
    const toOpen = async (page) => {
      await toRoom(page);
      await keypad(page, '214');
      for (let i = 0; i < 3; i++) {
        await page.waitForSelector('.qblock:not(.locked) .opt', { timeout: 10000 });
        await page.waitForFunction(() => !window.__hemy.st.lk.busy);
        await page.locator('.qblock .opt').first().click();
        await page.waitForTimeout(200);
      }
    };
    {
      const page = await w2page({ open: '1' });
      await toOpen(page);
      await screen(page, 'lk-open', 10000);
      await page.waitForTimeout(800);
      const t = await page.evaluate(() => document.querySelector('#stage > .screen:last-child').innerText);
      await page.fill('[data-screen="lk-open"] .input', 'a beer');
      const t0 = Date.now();
      await tapText(page, 'Send');
      await page.waitForFunction(() => /helps us test/.test(document.body.innerText), null, { timeout: 5000 });
      await screen(page, 'lk-key', 8000);
      const dt = Date.now() - t0;
      const oa = await mlog(page, '/open-answer$');
      ok('k-open-typed: the open question (with the test note) after the last answer, then the thanks, then the key', /bar/.test(t) && /Only for testing/.test(t) && oa.length === 1 && oa[0].body.via === 'typed' && oa[0].body.text === 'a beer' && dt > 1700, `${dt} ms ${JSON.stringify(oa)}`);
      await page.close();
    }
    {
      const page = await w2page({ open: '1', mockvoice: 'a glass of red wine' });
      await toOpen(page);
      await screen(page, 'lk-open', 10000);
      await page.waitForTimeout(600);
      await page.click('[data-screen="lk-open"] .mic');
      await page.waitForFunction(() => document.querySelector('[data-screen="lk-open"] .input').value.length > 0, null, { timeout: 8000 });
      await tapText(page, 'Send');
      await screen(page, 'lk-key', 8000);
      const oa = await mlog(page, '/open-answer$');
      ok('k-open-spoken: the transcript goes into the field and is sent with via "voice"', oa.length === 1 && oa[0].body.via === 'voice' && oa[0].body.text === 'a glass of red wine', JSON.stringify(oa));
      await page.close();
    }
    {
      const page = await w2page({ open: '1' });
      await toOpen(page);
      await screen(page, 'lk-open', 10000);
      await page.waitForTimeout(600);
      await tapText(page, 'Skip');
      await screen(page, 'lk-key', 8000);
      const oa = await mlog(page, '/open-answer$');
      ok('k-open-skip: Skip sends via "skip" with no text, then the key', oa.length === 1 && oa[0].body.via === 'skip' && oa[0].body.text === '', JSON.stringify(oa));
      await page.close();
    }
    {
      const page = await w2page({ open: '1', openwait: '10' });
      await toOpen(page);
      await screen(page, 'lk-open', 10000);
      const t0 = Date.now();
      await screen(page, 'lk-key', 16000);
      const oa = await mlog(page, '/open-answer$');
      ok('k-open-timeout: with nothing in the field the question skips itself after wait_s', oa.length === 1 && oa[0].body.via === 'skip' && Date.now() - t0 > 9500, `${Date.now() - t0} ms`);
      await page.close();
    }
    {
      const page = await w2page({});
      await toOpen(page);
      await screen(page, 'lk-key', 10000);
      ok('k-open-off: without open_answers no open question and no /open call', (await mlog(page, '/open$')).length === 0);
      await page.close();
    }
    // k-390: every new state on a phone: nothing runs off the side
    {
      // home: only the new microphone row is checked (the tiles' details overflow on a phone since the evening build)
      const wide = (page) => page.evaluate(() => { const W = innerWidth; const bad = []; document.querySelectorAll(document.querySelector('#stage > [data-screen="home"]') ? '.home-vx, .home-vx *' : '#stage > .screen:last-child *').forEach((el) => { const r = el.getBoundingClientRect(); if (r.width && r.right > W + 1 && getComputedStyle(el).visibility !== 'hidden') bad.push(el.className || el.tagName); }); return { sw: document.documentElement.scrollWidth, bad: bad.slice(0, 4) }; });
      const res = [];
      const vp = { width: 390, height: 844 };
      let page = await w2page({ mockvoice: 'Toblerone' }, vp);
      await page.mouse.click(200, 400); await screen(page, 'home'); await page.waitForTimeout(900); res.push(['home', await wide(page)]);
      await page.locator('.tile', { hasText: 'Lost key' }).click(); await screen(page, 'lk-room'); await page.waitForTimeout(900); res.push(['room', await wide(page)]);
      await keypad(page, '215'); await page.waitForSelector('.qblock:not(.locked) .opt'); await page.waitForTimeout(500); res.push(['question', await wide(page)]);
      await page.click('.qblock .vx-row .mic'); await page.waitForSelector('.sheet.heard'); await page.waitForTimeout(500); res.push(['heard', await wide(page)]);
      await page.close();
      page = await w2page({ mockvoice: '2 1 4', open: '1' }, vp);
      await page.mouse.click(200, 400); await screen(page, 'home'); await page.locator('.tile', { hasText: 'Lost key' }).click(); await screen(page, 'lk-room'); await page.waitForTimeout(600);
      await page.click('[data-screen="lk-room"] .vx-row .mic'); await page.waitForSelector('.sheet.room-heard'); await page.waitForTimeout(500); res.push(['room-heard', await wide(page)]);
      await page.locator('.sheet.room-heard button', { hasText: /^Yes$/ }).click();
      for (let i = 0; i < 3; i++) { await page.waitForSelector('.qblock:not(.locked) .opt'); await page.waitForFunction(() => !window.__hemy.st.lk.busy); await page.locator('.qblock .opt').first().click(); await page.waitForTimeout(200); }
      await screen(page, 'lk-open', 10000); await page.waitForTimeout(800); res.push(['open', await wide(page)]);
      await page.close();
      page = await w2page({ screen: 'ask' }, vp); await screen(page, 'ask'); await page.waitForTimeout(900); res.push(['ask', await wide(page)]); await page.close();
      const badOnes = res.filter(([, w]) => w.sw > 391 || w.bad.length);
      ok('k-390: home, room, question, heard, room-heard, open question and Ask at 390x844: no sideways scroll, nothing off the side', badOnes.length === 0, JSON.stringify(badOnes).slice(0, 300));
    }
  }

  // ------------------------------------------------------------------ 12. wave 2 on the real backend (real routes, real voice.js)
  // Needs a backend with HEMY_VOICE_ANSWERS=on and HEMY_VOICE_URL pointing to the voice role's mock service
  // (VOICE_MOCK=http://127.0.0.1:8088, scripted transcripts) and FAKE_WAV=<a wav with speech> for Chromium's fake
  // microphone. OPEN=1: the backend runs with HEMY_OPEN_ANSWERS=shadow (only 12 runs then: SKIP=1,...,11).
  const VOICE_MOCK = (process.env.VOICE_MOCK || '').replace(/\/$/, '');
  const FAKE_WAV = process.env.FAKE_WAV || '';
  if (!SKIP.has('12') && VOICE_MOCK && FAKE_WAV) {
    const hl = await (await fetch(BASE + 'api/health')).json();
    ok('12: the backend offers spoken answers (voice_answers)', hl.voice_answers === true, JSON.stringify({ voice_answers: hl.voice_answers, open_answers: hl.open_answers }));
    const fb = await chromium.launch({ executablePath: process.env.CHROMIUM || undefined, args: ['--no-sandbox', '--disable-gpu', '--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', '--use-file-for-fake-audio-capture=' + FAKE_WAV] });
    const scriptVoice = (items) => fetch(VOICE_MOCK + '/mock/script', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ items: items.map((t) => Object.assign({ speech_s: 2.0 }, typeof t === 'string' ? { transcript: t } : t)) }) });
    const rpage = async () => {
      const page = await fb.newPage({ viewport: { width: 1280, height: 800 } });
      page.on('pageerror', (e) => errors.push(String(e)));
      page.on('console', (m) => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errors.push(m.text()); });
      const reqs = recordRequests(page);
      await page.goto(BASE + '?noidle=1&time=night&lang=en');
      await page.waitForSelector('[data-screen="attract"]');
      await page.waitForTimeout(800);
      return { page, reqs };
    };
    const bodies = (reqs, re) => reqs.filter((r) => re.test(r.url) && r.method === 'POST').map((r) => { try { return JSON.parse(r.body); } catch (e) { return r.body; } });
    // answer every question; how: 'voice' | 'tap' | 'mix' (odd questions by voice); true answers
    const run = async (room, how) => {
      await post('/api/staff/reset', { room, templates: true, key: true });
      const { page, reqs } = await rpage();
      await page.mouse.click(640, 400);
      await screen(page, 'home');
      await page.locator('.tile', { hasText: 'Lost key' }).click();
      await screen(page, 'lk-room');
      await page.waitForTimeout(600);
      if (how === 'tap') await keypad(page, room);
      else {
        await scriptVoice([room.split('').join(' ')]);
        await page.click('[data-screen="lk-room"] .vx-row .mic');
        await page.waitForSelector('.sheet.room-heard', { timeout: 20000 });
        await page.locator('.sheet.room-heard button', { hasText: /^Yes$/ }).click();
      }
      let out = 'too many';
      let spoken = 0;
      for (let i = 0; i < 9; i++) {
        const w = await Promise.race([
          page.waitForSelector('#stage > [data-screen="lk-key"]', { timeout: 30000 }).then(() => 'lk-key'),
          page.waitForSelector('#stage > [data-screen="lk-human"]', { timeout: 30000 }).then(() => 'lk-human'),
          page.waitForSelector('#stage > [data-screen="lk-open"]', { timeout: 30000 }).then(() => 'lk-open'),
          page.waitForFunction((n) => { const l = window.__hemy.st.lk; return l && l.q && l.q.n > n && !l.busy && document.querySelector('.qblock:not(.locked) .opt'); }, i, { timeout: 30000 }).then(() => 'q'),
        ]);
        if (w !== 'q') { out = w; break; }
        const q = await page.evaluate(() => window.__hemy.st.lk.q);
        let tr = truth(q.sid);
        for (let k = 0; k < 30 && tr.qid !== q.qid; k++) { await page.waitForTimeout(100); tr = truth(q.sid); }
        const id = tr.true_ids[0] || 'dk';
        const label = q.options.find((o) => o.id === id).label;
        if (how === 'voice' || (how === 'mix' && i % 2 === 0)) {
          await scriptVoice([label]);
          await page.click('.qblock .vx-row .mic');
          await page.waitForSelector('.sheet.heard', { timeout: 20000 });
          await page.locator('.sheet.heard button', { hasText: /^Yes$/ }).click();
          spoken++;
        } else {
          const exact = new RegExp('^\\s*' + label.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '\\s*$');
          await page.locator('.qblock .opt').filter({ hasText: exact }).first().click();
        }
        await page.waitForTimeout(300);
      }
      return { page, reqs, out, spoken };
    };
    if (process.env.OPEN !== '1') {
      for (const [room, how] of [['104', 'voice'], ['105', 'mix'], ['101', 'tap']]) {
        const { page, reqs, out, spoken } = await run(room, how);
        const ans = bodies(reqs, /\/answer$/);
        const sp = bodies(reqs, /\/spoken$/);
        const shapes = [...new Set(ans.map((b) => Object.keys(b).sort().join()))];
        ok(`12: ${how === 'voice' ? 'speech only' : how === 'mix' ? 'a mix of speech and taps' : 'taps only'} (room ${room}): an outcome, every /answer has the body of a tap`, (out === 'lk-key' || out === 'lk-human') && shapes.length === 1 && shapes[0] === 'option_id,qid,response_ms' && sp.length === spoken, `${out}, ${ans.length} answers, ${sp.length} spoken`);
        if (how !== 'tap') {
          const rh = bodies(reqs, /room-heard$/);
          ok(`12: the room number by voice (room ${room}) went to /room-heard, then /start after Yes`, rh.length === 1 && rh[0].lang === 'en' && bodies(reqs, /lostkey\/start$/)[0].room === room);
        }
        const listen = reqs.filter((r) => /\/api\/voice\/listen$/.test(r.url)).length;
        ok(`12: (room ${room}) the speech went through /api/voice/listen of the real server`, how === 'tap' ? listen === 0 : listen >= spoken + 1, String(listen));
        await page.close();
        await post('/api/staff/reset', { room, templates: true, key: true });
      }
      // the trigger, typed and spoken, against the server's B (needs HEMY_LOSTKEY_INTENT=on; replay: the word list)
      {
        const { page } = await rpage();
        await page.mouse.click(640, 400);
        await screen(page, 'home');
        await page.locator('.tile', { hasText: 'Ask Hemy' }).click();
        await screen(page, 'ask');
        await page.waitForTimeout(600);
        await page.fill('.ask-input', 'I lost my key');
        await page.keyboard.press('Enter');
        const typed = await page.waitForSelector('#stage > [data-screen="lk-room"]', { timeout: 15000 }).then(() => true, () => false);
        ok('12: "I lost my key" typed in Ask Hemy starts the flow (real server)', typed);
        await page.close();
      }
      {
        const { page, reqs } = await rpage();
        await page.mouse.click(640, 400);
        await screen(page, 'home');
        await page.waitForTimeout(600);
        await scriptVoice(['Ich habe meinen Schlüssel verloren']);
        await page.click('.home-vx .mic');
        const spoken = await page.waitForSelector('#stage > [data-screen="lk-room"]', { timeout: 20000 }).then(() => true, () => false);
        ok('12: "Ich habe meinen Schlüssel verloren" said on the home screen starts the flow (real server)', spoken, JSON.stringify(bodies(reqs, /assistant\/ask$/)));
        await page.close();
      }
      {
        const { page } = await rpage();
        await page.mouse.click(640, 400);
        await screen(page, 'home');
        await page.locator('.tile', { hasText: 'Ask Hemy' }).click();
        await screen(page, 'ask');
        await page.waitForTimeout(600);
        await page.fill('.ask-input', 'I found a key in the lobby');
        await page.keyboard.press('Enter');
        await page.waitForTimeout(4000);
        ok('12: "I found a key in the lobby" does not start the flow (real server)', (await page.evaluate(() => document.querySelector('#stage > .screen:last-child').dataset.screen)) === 'ask');
        await page.close();
      }
    } else {
      // the open question on the real server (HEMY_OPEN_ANSWERS=shadow): spoken, then typed, then skipped
      for (const [room, how] of [['104', 'voice'], ['105', 'typed'], ['101', 'skip']]) {
        const { page, reqs, out } = await run(room, 'tap');
        const shown = out === 'lk-open';
        if (shown) {
          await page.waitForTimeout(800);
          if (how === 'voice') {
            await scriptVoice(['ein Glas Rotwein']);
            await page.click('[data-screen="lk-open"] .mic');
            await page.waitForFunction(() => document.querySelector('[data-screen="lk-open"] .input').value.length > 0, null, { timeout: 20000 });
            await tapText(page, 'Send');
          } else if (how === 'typed') {
            await page.fill('[data-screen="lk-open"] .input', 'a beer');
            await tapText(page, 'Send');
          } else await tapText(page, 'Skip');
        }
        const res = await Promise.race([screen(page, 'lk-key', 15000).then(() => 'lk-key'), screen(page, 'lk-human', 15000).then(() => 'lk-human')]).catch(() => 'none');
        const oa = bodies(reqs, /open-answer$/);
        ok(`12 open: (${how}, room ${room}) the open question came after the last answer, then the result`, shown && res !== 'none' && oa.length === 1 && oa[0].via === (how === 'typed' ? 'typed' : how), `${out} -> ${res} ${JSON.stringify(oa)}`);
        await page.close();
        await post('/api/staff/reset', { room, templates: true, key: true });
      }
      const rows = await (await fetch(BASE + 'api/staff/open-answers')).json().catch(() => ({}));
      info('open answers stored for staff', JSON.stringify((rows.rows || []).map((r) => [r.via, r.words, r.verdict])));
    }
    await fb.close();
  } else if (!SKIP.has('12')) info('12 skipped', 'set VOICE_MOCK and FAKE_WAV (see the comment of section 12)');
  // ------------------------------------------------------------------ 13. the testers' fixes (5 Dec) on the mock layer
  // T11/R15 one greeting on the sleeping screen (also when no animation ever finishes, and with reduced motion), R11
  // the microphone stays after a failed turn, R9 8 s on "I understood" and a touch stops it, R10 the room pad's
  // digits and places, T6 the hint, R8 Hemy's voice (speak "on", and nothing with "off"), R13 a day with a request,
  // the room pad from a keyboard, and every flow screen with reduced motion.
  if (!SKIP.has('13')) {
    const m13 = async (q, opts) => {
      const ctx = await browser.newContext(Object.assign({ viewport: { width: 1280, height: 800 } }, opts || {}));
      const page = await ctx.newPage();
      page.on('pageerror', (e) => errors.push(String(e)));
      page.on('console', (m) => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errors.push(m.text()); });
      if (opts && opts.init) await page.addInitScript(opts.init);
      await page.goto(BASE + '?' + new URLSearchParams(Object.assign({ mock: '1', fast: '1', noidle: '1', time: 'day', lang: 'en' }, q)));
      await page.waitForSelector('#stage > .screen', { timeout: 20000 });
      page._ctx = ctx;
      return page;
    };
    const close13 = async (page) => { await page._ctx.close(); };
    const mlog13 = (page, re) => page.evaluate((s) => window.__hemyMock.log.filter((x) => new RegExp(s).test(x.path)).map((x) => ({ path: x.path, body: x.body })), re);
    const home13 = async (page) => {
      await page.waitForSelector('#stage > [data-screen="attract"]', { timeout: 15000 });
      for (let i = 0; i < 5; i++) {
        await page.waitForTimeout(300);
        await page.locator('#stage > [data-screen="attract"] .a-langs .lang', { hasText: 'English' }).click().catch(() => {});
        if (await page.waitForSelector('#stage > [data-screen="home"]', { timeout: 3000 }).then(() => true, () => false)) break;
      }
    };
    const room13 = async (page) => { await home13(page); await page.locator('.tile', { hasText: 'Lost key' }).click(); await screen(page, 'lk-room'); await page.waitForTimeout(500); };
    const q13 = async (page, room) => { await room13(page); await keypad(page, room || '215'); await page.waitForSelector('.qblock:not(.locked) .opt', { timeout: 15000 }); await page.waitForTimeout(300); };
    // how many greeting lines can be seen (opacity above 0.5), and how many exist
    const greet = (page) => page.evaluate(() => { const ls = Array.prototype.slice.call(document.querySelectorAll('#stage > [data-screen="attract"] .roll-line')); return { n: ls.length, seen: ls.filter((l) => parseFloat(getComputedStyle(l).opacity) > 0.5).length, text: ls.map((l) => l.querySelector('h1').textContent) }; });

    // T11: animations that never finish (a tab in the background): the old code stacked every language
    {
      const freeze = 'const o = Element.prototype.animate; Element.prototype.animate = function () { const a = o.apply(this, arguments); try { a.pause(); } catch (e) {} return a; };';
      const page = await m13({}, { init: freeze });
      await screen(page, 'attract');
      const seen = [];
      for (let i = 0; i < 9; i++) { await page.waitForTimeout(1100); seen.push(await greet(page)); }
      const langs = new Set(seen.map((g) => g.text[g.text.length - 1]));
      ok('T11: no animation ever finishes: at most two greeting lines exist and the greeting still rolls', seen.every((g) => g.n <= 2) && langs.size >= 2, JSON.stringify(seen.map((g) => g.n)));
      await close13(page);
    }
    // T11/R15: reduced motion: exactly one greeting line at every moment, and it changes language
    {
      const page = await m13({}, { reducedMotion: 'reduce' });
      await screen(page, 'attract');
      const seen = [];
      for (let i = 0; i < 9; i++) { await page.waitForTimeout(800); seen.push(await greet(page)); }
      const langs = new Set(seen.map((g) => g.text[0]));
      ok('T11/R15: reduced motion: exactly one greeting (one language) at every moment, and the lines swap', seen.every((g) => g.n === 1 && g.seen === 1) && langs.size >= 2, JSON.stringify(seen.map((g) => g.n + ':' + g.seen)));
      await close13(page);
    }
    // T11: normal motion: at most one line visible outside the 320 ms change
    {
      const page = await m13({});
      await screen(page, 'attract');
      let worst = 0; let most = 0;
      for (let i = 0; i < 24; i++) { await page.waitForTimeout(450); const g = await greet(page); most = Math.max(most, g.n); if (g.seen > 1) worst++; }
      ok('T11: normal motion: never more than two lines in the page, two seen at once at most in one sample of 24 (the change itself)', most <= 2 && worst <= 1, `max lines ${most}, samples with two seen ${worst}`);
      await close13(page);
    }
    // R15: every flow screen with reduced motion: one complete state, nothing hidden by an animation
    {
      const page = await m13({ mockvoice: 'Rivella' }, { reducedMotion: 'reduce' });
      const hiddenParts = () => page.evaluate(() => { const bad = []; document.querySelectorAll('#stage > .screen:last-child [data-in], #stage > .screen:last-child .btn, #stage > .screen:last-child h1, #stage > .screen:last-child .opt').forEach((el) => { const cs = getComputedStyle(el); const r = el.getBoundingClientRect(); if (r.width && cs.visibility !== 'hidden' && parseFloat(cs.opacity) < 0.9 && !el.closest('.wait') && !el.disabled) bad.push((el.className || el.tagName) + ':' + cs.opacity); }); return bad; });
      const res = [];
      await home13(page); await page.waitForTimeout(300); res.push(['home', await hiddenParts()]);
      await page.locator('.tile', { hasText: 'Lost key' }).click(); await screen(page, 'lk-room'); await page.waitForTimeout(300); res.push(['room', await hiddenParts()]);
      await keypad(page, '215'); await page.waitForSelector('.qblock:not(.locked) .opt'); await page.waitForTimeout(300); res.push(['question', await hiddenParts()]);
      await page.click('.qblock .vx-row .mic'); await page.waitForSelector('.sheet.heard'); await page.waitForTimeout(300); res.push(['heard', await hiddenParts()]);
      await page.locator('.sheet.heard button', { hasText: /^Yes$/ }).click();
      await page.waitForSelector('.qblock:not(.locked) .opt'); await page.waitForTimeout(300); res.push(['question 2', await hiddenParts()]);
      const bad = res.filter(([, b]) => b.length);
      ok('R15: home, room, question, heard and the next question with reduced motion: every part fully shown', bad.length === 0, JSON.stringify(bad).slice(0, 300));
      await close13(page);
    }
    // R10 (T8): the pad takes room_digits_max digits and shows exactly that many places; 4 when the server is silent
    {
      const page = await m13({ roomdigits: '3' });
      await room13(page);
      for (const d of '2154') await page.locator('.pad .key', { hasText: new RegExp(`^${d}$`) }).first().click();
      const a = await page.evaluate(() => ({ digits: window.__hemy.st.digits.join(''), places: document.querySelectorAll('.dots .dot').length, filled: document.querySelectorAll('.dots .dot:not(.empty)').length }));
      await close13(page);
      const page2 = await m13({ nocatalog: '1' });
      await room13(page2);
      const b0 = await page2.evaluate(() => document.querySelectorAll('.dots .dot').length);
      for (const d of '21543') await page2.locator('.pad .key', { hasText: new RegExp(`^${d}$`) }).first().click();
      const b = await page2.evaluate(() => ({ digits: window.__hemy.st.digits.join(''), places: document.querySelectorAll('.dots .dot').length, filled: document.querySelectorAll('.dots .dot:not(.empty)').length }));
      ok('R10: room_digits_max 3: a 4th digit is not taken, 3 places shown; without the field: 4 digits, 4 places', a.digits === '215' && a.places === 3 && a.filled === 3 && b0 === 4 && b.digits === '2154' && b.places === 4 && b.filled === 4, JSON.stringify({ a, b0, b }));
      await close13(page2);
    }
    // R10: a spoken room number longer than the pad's limit is not taken
    {
      const page = await m13({ roomdigits: '3', mockvoice: '2 1 4 5' });
      await room13(page);
      await page.click('[data-screen="lk-room"] .vx-row .mic');
      await page.waitForFunction(() => /catch the number/.test((document.querySelector('[data-screen="lk-room"] .vx-said') || {}).textContent || ''), null, { timeout: 8000 });
      ok('R10: "2 1 4 5" with room_digits_max 3 is not offered as a room; the microphone stays', !(await page.$('.sheet.room-heard')) && (await page.locator('[data-screen="lk-room"] .vx-row .mic').count()) === 1);
      await close13(page);
    }
    // the room pad from a keyboard (a laptop, a phone with a keyboard): digits, Backspace, Enter
    {
      const page = await m13({ roomdigits: '3' });
      await room13(page);
      await page.keyboard.type('2199');
      await page.keyboard.press('Backspace');
      await page.keyboard.type('5');
      const d = await page.evaluate(() => window.__hemy.st.digits.join(''));
      await page.keyboard.press('Enter');
      await page.waitForSelector('.qblock:not(.locked) .opt', { timeout: 10000 });
      const st0 = await mlog13(page, '/api/lostkey/start$');
      ok('the room pad takes digits, Backspace and Enter from a keyboard (at most 3 here)', d === '215' && st0.length === 1 && st0[0].body.room === '215', d);
      await close13(page);
    }
    // T6: the hint beside the microphone says what speaking does
    {
      const page = await m13({ mockvoice: 'Rivella' });
      await q13(page);
      const hint = await page.locator('.qblock .vx-hint').innerText();
      ok('T6: the hint says to say one of the answers shown, or "I don\'t know"', /one of the answers shown/.test(hint) && /I don.t know/.test(hint), hint);
      await close13(page);
    }
    // R9 (T9): a touch on the screen stops the 8 s countdown; Yes still answers; nothing goes by itself
    {
      const page = await m13({ mockvoice: 'Rivella' });
      await q13(page);
      const id = await page.evaluate(() => window.__hemy.st.lk.q.qid);
      await page.click('.qblock .vx-row .mic');
      await page.waitForSelector('.sheet.heard');
      await page.waitForTimeout(2000);
      const w1 = await page.evaluate(() => document.querySelector('.heard-ring').getBoundingClientRect().width);
      await page.mouse.click(30, 400);   // the field, away from every button
      await page.waitForTimeout(9000);
      const after = (await mlog13(page, '/answer$')).filter((r) => r.body.qid === id);
      const hint = await page.evaluate(() => (document.querySelector('.sheet.heard .heard-hint') || {}).textContent || '');
      await page.locator('.sheet.heard button', { hasText: /^Yes$/ }).click();
      await page.waitForTimeout(400);
      const yes = (await mlog13(page, '/answer$')).filter((r) => r.body.qid === id);
      ok('R9: the ring counts down; a touch stops it ("Tap Yes or No"), nothing is sent by itself, Yes then sends', w1 > 0 && after.length === 0 && /Yes or No/.test(hint) && yes.length === 1 && yes[0].body.option_id === 'b', JSON.stringify({ w1, after: after.length, hint, yes: yes.length }));
      await close13(page);
    }
    // R9: with reduced motion the countdown still runs (a timer, not an animation) and answers after 8 s
    {
      const page = await m13({ mockvoice: 'Toblerone' }, { reducedMotion: 'reduce' });
      await q13(page);
      const id = await page.evaluate(() => window.__hemy.st.lk.q.qid);
      await page.click('.qblock .vx-row .mic');
      await page.waitForSelector('.sheet.heard');
      const t0 = Date.now();
      await page.waitForTimeout(3000);
      const w = await page.evaluate(() => { const r = document.querySelector('.heard-ring'); return r.getBoundingClientRect().width / r.parentNode.getBoundingClientRect().width; });
      await page.waitForFunction((x) => window.__hemyMock.log.some((r) => /\/answer$/.test(r.path) && r.body.qid === x), id, { timeout: 12000 });
      const dt = Date.now() - t0;
      ok('R9: reduced motion: the ring shrinks by the timer and the heard option goes after about 8 s', w > 0.45 && w < 0.75 && dt > 4500 && dt < 9500, `${(w * 100).toFixed(0)}% after 3 s, sent after ${dt + 0} ms`);
      await close13(page);
    }
    // R11: no microphone found at the first turn: the button stays, disabled, with the line, here and on the next question
    {
      const page = await m13({ mockvoice: 'nodevice' });
      await q13(page);
      await page.click('.qblock .vx-row .mic');
      await page.waitForFunction(() => /no microphone here/.test((document.querySelector('.qblock .vx-hint') || {}).textContent || ''), null, { timeout: 8000 });
      const a = await page.evaluate(() => { const m = document.querySelector('.qblock .vx-row .mic'); return { mic: !!m, disabled: !!(m && m.disabled) }; });
      const id = await page.evaluate(() => window.__hemy.st.lk.q.qid);
      await page.locator('.qblock .opt').first().click();
      await page.waitForFunction((x) => window.__hemy.st.lk.q && window.__hemy.st.lk.q.qid !== x && document.querySelector('.qblock:not(.locked) .opt'), id, { timeout: 10000 });
      const b = await page.evaluate(() => { const m = document.querySelector('.qblock .vx-row .mic'); return { mic: !!m, disabled: !!(m && m.disabled), line: (document.querySelector('.qblock .vx-hint') || {}).textContent || '' }; });
      ok('R11: no microphone found: the button stays disabled with "There is no microphone here", also on the next question', a.mic && a.disabled && b.mic && b.disabled && /no microphone here/.test(b.line), JSON.stringify({ a, b }));
      await close13(page);
    }
    // R11: on home, a turn that heard nothing, then a voice service that is down: the microphone stays
    {
      const page = await m13({ mockvoice: 'silence;offline' });
      await home13(page); await page.waitForTimeout(400);
      await page.click('.home-vx .mic');
      await page.waitForFunction(() => window.__hemyMockVoice.started === 1 && document.querySelector('.home-vx .mic').dataset.state === 'idle', null, { timeout: 8000 });
      await page.waitForFunction(() => /did not hear anything/.test((document.querySelector('.home-vx .vx-hint') || {}).textContent || ''), null, { timeout: 8000 }).catch(() => null);
      const none = await page.evaluate(() => (document.querySelector('.home-vx .vx-hint') || {}).textContent || '');
      await page.waitForTimeout(300);
      await page.click('.home-vx .mic');
      await page.waitForFunction(() => /did not work/.test((document.querySelector('.home-vx .vx-said') || {}).textContent || ''), null, { timeout: 8000 });
      ok('R11: home: nothing heard ("I did not hear anything" in the hint\'s place), then the service down ("That did not work"): the microphone stays', /did not hear anything/.test(none) && (await page.locator('.home-vx .mic:not([disabled])').count()) === 1 && (await page.evaluate(() => document.querySelector('#stage > .screen:last-child').dataset.screen)) === 'home', none);
      await close13(page);
    }
    // R8: speak "off" (the default): nothing is spoken, no speaker button
    {
      const page = await m13({ mockvoice: 'Rivella' });
      await q13(page);
      const r = await page.evaluate(() => ({ spoken: (window.__hemyMockVoice.spoken || []).length, sp: !!window.__hemy.sp.obj }));
      await page.evaluate(() => window.__hemy.goAttract(true));
      await home13(page);
      const btn = await page.locator('.speak-btn').count();
      ok('R8: speak "off": nothing spoken, no speaker object, no speaker button', r.spoken === 0 && !r.sp && btn === 0, JSON.stringify(r));
      await close13(page);
    }
    // R8: speak "on": the screen's own lines in the screen's language, after the screen is drawn, never an option or a
    // room number; stopped on a screen change and before the microphone opens; the speaker button turns it off
    {
      const page = await m13({ speak: '1', mockvoice: 'Rivella', speakms: '600' });
      await home13(page);
      await page.waitForTimeout(400);
      const h1 = await page.evaluate(() => (window.__hemyMockVoice.spoken || []).map((x) => x.text));
      await page.locator('.tile', { hasText: 'Lost key' }).click(); await screen(page, 'lk-room'); await page.waitForTimeout(400);
      await keypad(page, '215');
      await page.waitForSelector('.qblock:not(.locked) .opt'); await page.waitForTimeout(1600);
      const stopsBefore = await page.evaluate(() => window.__hemyMockVoice.stops || 0);
      await page.click('.qblock .vx-row .mic');
      const stopsAfter = await page.evaluate(() => window.__hemyMockVoice.stops || 0);
      await page.waitForSelector('.sheet.heard'); await page.waitForTimeout(400);
      const all = await page.evaluate(() => (window.__hemyMockVoice.spoken || []).map((x) => ({ text: x.text, lang: x.lang, screen: x.screen })));
      const opts = await page.evaluate(() => window.__hemy.st.lk.q.options.map((o) => o.label));
      const texts = all.map((x) => x.text);
      const said = (re) => texts.some((t) => re.test(t));
      const noOption = !texts.some((t) => opts.some((o) => o.length > 3 && t.indexOf(o) >= 0));
      ok('R8: speak "on": home greeting, "Which room", the greeting, the question, the "I understood" line, in English', /How can I help/.test(h1.join('|')) && said(/Which room is yours/) && said(/sorry about your key|few questions/i) && said(/minibar/) && said(/Correct\? Tap Yes/) && all.every((x) => x.lang === 'en'), JSON.stringify(texts).slice(0, 400));
      ok('R8: never an answer option or a room number aloud; speech stops before the microphone opens', noOption && !texts.some((t) => /\b215\b/.test(t)) && stopsAfter > stopsBefore, `${stopsBefore}->${stopsAfter}`);
      await page.locator('.sheet.heard button', { hasText: /^Yes$/ }).click();
      await page.evaluate(() => window.__hemy.goAttract(true));
      await home13(page);
      await page.waitForTimeout(300);
      const n0 = await page.evaluate(() => window.__hemyMockVoice.spoken.length);
      await page.locator('.speak-btn').click();
      const off = await page.evaluate(() => ({ st: window.__hemy.st.speak, label: document.querySelector('.speak-btn').getAttribute('aria-label') }));
      await page.locator('.tile', { hasText: 'Lost key' }).click(); await screen(page, 'lk-room'); await page.waitForTimeout(600);
      const n1 = await page.evaluate(() => window.__hemyMockVoice.spoken.length);
      ok('R8: the speaker button turns Hemy\'s voice off for this visit (nothing more is spoken)', off.st === false && /on/.test(off.label) && n1 === n0, JSON.stringify({ off, n0, n1 }));
      await close13(page);
    }
    // R8: speak "on" but the voice service cannot speak (tts_ok false): nothing is spoken, no button
    {
      const page = await m13({ speak: '1', notts: '1' });
      await home13(page); await page.waitForTimeout(500);
      const r = await page.evaluate(() => ({ spoken: (window.__hemyMockVoice.spoken || []).length, btn: !!document.querySelector('.speak-btn') }));
      ok('R8: speak "on" without working speech (tts_ok false): nothing spoken, no speaker button', r.spoken === 0 && !r.btn, JSON.stringify(r));
      await close13(page);
    }
    // R13 (T1): a request with a day: the day row (today up to six days ahead), the request carries "day"
    {
      const page = await m13({});
      await home13(page);
      await page.locator('.tile', { hasText: 'Book' }).click(); await screen(page, 'book');
      await page.locator('.kinds .ocard', { hasText: 'massage' }).click();
      await page.waitForSelector('.choices.days .choice');
      const days = await page.evaluate(() => Array.prototype.map.call(document.querySelectorAll('.choices.days .choice'), (b) => b.dataset.day));
      await page.locator('.choices.days .choice').nth(2).click();
      await page.locator('.times .key', { hasText: '14:00' }).click();
      await screen(page, 'book');
      await keypad(page, '214');
      await page.waitForFunction(() => window.__hemy.st.bk && window.__hemy.st.bk.step === 'done', null, { timeout: 8000 });
      await page.waitForTimeout(600);
      const req = await mlog13(page, '/api/assistant/request$');
      const when = await page.evaluate(() => document.querySelector('#stage > .screen:last-child .facts').innerText);
      ok('R13: seven days from today, the third chosen goes with the request as "day", the screen names it', days.length === 7 && req.length === 1 && req[0].body.day === days[2] && req[0].body.detail === '14:00' && /14:00/.test(when) && !/Today|Tomorrow/.test(when), JSON.stringify({ days, body: req[0] && req[0].body, when }));
      await close13(page);
      const page2 = await m13({ noday: '1' });
      await home13(page2);
      await page2.locator('.tile', { hasText: 'Book' }).click(); await screen(page2, 'book');
      await page2.locator('.kinds .ocard', { hasText: 'massage' }).click();
      await page2.waitForSelector('.times .key');
      const nod = await page2.locator('.choices.days').count();
      await page2.locator('.times .key', { hasText: '18:00' }).click();
      await keypad(page2, '214');
      await page2.waitForFunction(() => window.__hemy.st.bk && window.__hemy.st.bk.step === 'done', null, { timeout: 8000 });
      const req2 = await mlog13(page2, '/api/assistant/request$');
      ok('R13: a server without request_day: no day row and no "day" in the request (as before)', nod === 0 && req2.length === 1 && !('day' in req2[0].body), JSON.stringify(req2[0] && req2[0].body));
      await close13(page2);
    }
    // the typing on a phone (an Android-sized touch screen): the answer sheet and the open question take typed text
    {
      const phone = { viewport: { width: 412, height: 915 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 };
      const page = await m13({ open: '1' }, phone);
      await page.waitForSelector('#stage > [data-screen="attract"]');
      await page.tap('#stage > [data-screen="attract"]');
      await screen(page, 'home');
      await page.locator('.tile', { hasText: 'Lost key' }).tap(); await screen(page, 'lk-room'); await page.waitForTimeout(500);
      for (const d of '214') await page.locator('.pad .key', { hasText: new RegExp(`^${d}$`) }).first().tap();
      await page.locator('.pad .key.go').tap();
      await page.waitForSelector('.qblock:not(.locked) .opt', { timeout: 10000 });
      await page.waitForTimeout(500);
      await page.locator('.q-actions .btn', { hasText: 'Type my answer' }).tap();
      await page.waitForSelector('.sheet .input');
      await page.waitForTimeout(500);
      const focused = await page.evaluate(() => document.activeElement && document.activeElement.classList.contains('input'));
      const tHint = await page.locator('.sheet .type-hint').innerText().catch(() => '');
      // the Android keyboard takes the lower half (Chrome 106 shrinks the page): the field must stay in sight (it
      // stands in the upper part of the sheet; kiosk.js keeps the unit and the height while a field has focus)
      await page.setViewportSize({ width: 412, height: 460 });
      await page.waitForTimeout(400);
      const inView = await page.evaluate(() => { const r = document.querySelector('.sheet .input').getBoundingClientRect(); return { top: Math.round(r.top), bottom: Math.round(r.bottom), h: innerHeight }; });
      ok('phone typing: with the keyboard open the field stays in sight; the sheet says what to type (T6)', inView.top >= 0 && inView.bottom <= inView.h && /one of the answers/.test(tHint) && /I don.t know/.test(tHint), `${JSON.stringify(inView)} ${tHint}`);
      await page.locator('.sheet .input').fill('Rivella');
      await page.locator('.sheet .btn', { hasText: 'Send' }).tap();
      await page.waitForSelector('.sheet h1.confirm-h', { timeout: 8000 });
      const conf = await page.locator('.sheet h1.confirm-h').innerText();
      ok('phone typing: "Type my answer" focuses the field, the typed answer is read ("Did you mean")', focused && /Rivella/.test(conf), conf);
      await page.setViewportSize({ width: 412, height: 915 });
      await close13(page);
    }
  }
  // ------------------------------------------------------------------ 14. "two ways" and "call the manager" (addendum B2, B3)
  // On the mock layer: Ask's offer buttons, one alert per tap, the number after wait_s, no button with call: false;
  // inside the check a two-ways remark (typed or spoken) is never an understood answer and changes nothing; the
  // number screens outside a check get the call button only with call: true.
  if (!SKIP.has('14')) {
    const m14 = async (q, vp) => {
      const ctx = await browser.newContext({ viewport: vp || { width: 1280, height: 800 } });
      const page = await ctx.newPage();
      page.on('pageerror', (e) => errors.push(String(e)));
      page.on('console', (m) => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errors.push(m.text()); });
      await page.goto(BASE + '?' + new URLSearchParams(Object.assign({ mock: '1', fast: '1', noidle: '1', time: 'day', lang: 'en' }, q)));
      await page.waitForSelector('#stage > .screen', { timeout: 20000 });
      page._ctx = ctx;
      return page;
    };
    const log14 = (page, re) => page.evaluate((s) => window.__hemyMock.log.filter((x) => new RegExp(s).test(x.path)).map((x) => ({ path: x.path, body: x.body })), re);
    const ask14 = async (page, text) => {
      const n = await page.locator('.ask-msg.hemy:not(.thinking)').count();
      await page.fill('.ask-input', text);
      await page.locator('.ask-send').click();
      await page.waitForFunction((k) => document.querySelectorAll('.ask-msg.hemy:not(.thinking)').length > k, n, { timeout: 10000 });
    };
    const cur = (page) => page.evaluate(() => document.querySelector('#stage > .screen:last-child').dataset.screen);
    // B2 in Ask: the two ways with both buttons, no start; B3: one alert per tap, the line, the number after wait_s
    {
      const page = await m14({ screen: 'ask', askwait: '3' });
      await screen(page, 'ask');
      await page.waitForTimeout(500);
      await ask14(page, 'I lost my key but I don\'t want to answer questions');
      const last = page.locator('.ask-msg.hemy:not(.thinking)').last();
      const b = { lk: await last.locator('.ask-off-lk').count(), call: await last.locator('.ask-call').count(), text: await last.innerText() };
      ok('B2 Ask: "lost my key, no questions" shows the two ways with "Answer the questions" and "Call the manager", and stays on Ask',
        b.lk === 1 && b.call === 1 && /two ways/.test(b.text) && (await cur(page)) === 'ask', JSON.stringify(b));
      await last.locator('.ask-call').click();
      await page.waitForSelector('.ask-msg.call-sent', { timeout: 8000 });
      await page.locator('.ask-call').first().click({ force: true, timeout: 1500 }).catch(() => {});   // a second tap: no second alert
      await page.waitForTimeout(400);
      const calls = await log14(page, '/api/assistant/call$');
      const off = await page.evaluate(() => Array.prototype.every.call(document.querySelectorAll('.ask-call'), (x) => x.disabled));
      ok('B3 Ask: the call button sends one POST /api/assistant/call with the language, says the manager is alerted, and stays off',
        calls.length === 1 && calls[0].body.lang === 'en' && off && /alerted the manager/.test(await page.locator('.ask-msg.call-sent').innerText()), JSON.stringify(calls));
      const later = await page.waitForSelector('.ask-msg.call-later', { timeout: 6000 }).then(() => true, () => false);
      ok('B3 Ask: after wait_s the manager\'s number is added', later && /\+41 61 555 01 23/.test((await page.locator('.ask-msg.call-later').innerText()).replace(/\s+/g, ' ')));
      await page._ctx.close();
    }
    {
      const page = await m14({ screen: 'ask' });
      await screen(page, 'ask');
      await page.waitForTimeout(500);
      await ask14(page, 'I lost my key, is there another way?');
      await page.locator('.ask-msg.hemy:not(.thinking)').last().locator('.ask-off-lk').click();
      const toRoom = await page.waitForSelector('#stage > [data-screen="lk-room"]', { timeout: 8000 }).then(() => true, () => false);
      ok('B2 Ask: "Answer the questions" starts the lost-key flow at the room number, as start = "lost_key" does', toRoom);
      await page._ctx.close();
    }
    // B3 in Ask: an answer that names the reception carries the button; with call false it does not exist; a failed call gives the number
    {
      const page = await m14({ screen: 'ask', askcallfail: '1' });
      await screen(page, 'ask');
      await page.waitForTimeout(500);
      await ask14(page, 'Can I borrow an umbrella?');
      const n = await page.locator('.ask-msg.hemy:not(.thinking)').last().locator('.ask-call').count();
      await page.locator('.ask-msg.hemy:not(.thinking)').last().locator('.ask-call').click();
      const fail = await page.waitForSelector('.ask-msg.call-fail', { timeout: 8000 }).then(() => true, () => false);
      ok('B3 Ask: a "don\'t know, ask the reception" answer has the call button; ok = false shows the number line', n === 1 && fail && /\+41 61 555 01 23/.test((await page.locator('.ask-msg.call-fail').innerText()).replace(/\s+/g, ' ')));
      await page._ctx.close();
    }
    {
      const page = await m14({ screen: 'ask', noaskcall: '1' });
      await screen(page, 'ask');
      await page.waitForTimeout(500);
      await ask14(page, 'Can I borrow an umbrella?');
      await ask14(page, 'I lost my key but I don\'t want to answer questions');
      ok('B3 Ask: with call = false no call button exists anywhere (the lost-key choice still does)',
        (await page.locator('.ask-call').count()) === 0 && (await page.locator('.ask-off-lk').count()) === 1);
      await page._ctx.close();
    }
    // B2 inside the check: typed ("Something else to tell Hemy?") and spoken; nothing changes; Continue, then the call
    {
      const page = await m14({ mockvoice: 'is there another way' });
      await page.waitForSelector('#stage > [data-screen="attract"]', { timeout: 15000 });
      for (let i = 0; i < 5; i++) {
        await page.waitForTimeout(300);
        await page.locator('#stage > [data-screen="attract"] .a-langs .lang', { hasText: 'English' }).click().catch(() => {});
        if (await page.waitForSelector('#stage > [data-screen="home"]', { timeout: 3000 }).then(() => true, () => false)) break;
      }
      await page.locator('.tile', { hasText: 'Lost key' }).click();
      await screen(page, 'lk-room');
      await page.waitForTimeout(500);
      await keypad(page, '215');
      await page.waitForSelector('.qblock:not(.locked) .opt', { timeout: 15000 });
      await page.waitForTimeout(400);
      const q0 = await page.evaluate(() => window.__hemy.st.lk.q.qid);
      await page.locator('.q-actions .btn', { hasText: 'Type my answer' }).click();
      await page.locator('.sheet .btn', { hasText: 'Something else' }).click();
      await page.locator('.sheet .input').fill('I don\'t want to answer these questions');
      await page.locator('.sheet .btn', { hasText: 'Send' }).click();
      const tw = await page.waitForSelector('.sheet.two-ways', { timeout: 8000 }).then(() => true, () => false);
      const twText = tw ? await page.locator('.sheet.two-ways').innerText() : '';
      ok('B2 check (typed): the remark shows the two-ways line with "Continue with the questions" and "Call the manager"',
        tw && /two ways/.test(twText) && /Continue with the questions/.test(twText) && /Call the manager/.test(twText), twText.replace(/\s+/g, ' ').slice(0, 160));
      await page.locator('.sheet.two-ways .btn', { hasText: 'Continue with the questions' }).click();
      await page.waitForTimeout(500);
      const back = await page.evaluate(() => ({ qid: window.__hemy.st.lk.q.qid, sheet: !!document.querySelector('.sheet'), opts: document.querySelectorAll('.qblock:not(.locked) .opt').length, screen: document.querySelector('#stage > .screen:last-child').dataset.screen }));
      const answers = await log14(page, '/answer$');
      ok('B2 check (typed): Continue goes back to the same question; nothing was answered', back.qid === q0 && !back.sheet && back.opts > 0 && back.screen === 'lk-question' && answers.length === 0, JSON.stringify(back) + ' answers ' + answers.length);
      await page.click('.qblock .vx-row .mic');
      const tw2 = await page.waitForSelector('.sheet.two-ways', { timeout: 10000 }).then(() => true, () => false);
      const heard = await page.locator('.sheet.heard, .sheet h1.confirm-h').count();
      ok('B2 check (spoken): "is there another way" shows the two ways, never an "I understood" sheet', tw2 && heard === 0);
      await page.locator('.sheet.two-ways .btn', { hasText: 'Call the manager' }).click();
      await screen(page, 'lk-human');
      await page.waitForTimeout(500);
      const ho = await log14(page, '/api/lostkey/handover$');
      ok('B2 check: "Call the manager" is the page\'s own hand-over (lk-human, one /api/lostkey/handover)', ho.length === 1, JSON.stringify(ho));
      await page._ctx.close();
    }
    // B3 on a number screen outside a check (desk-help): the button with call = true, none with call = false
    {
      const page = await m14({ screen: 'desk-help' });
      await screen(page, 'desk-help');
      await page.waitForTimeout(600);
      const n = await page.locator('.call-manager').count();
      await page.locator('.call-manager').click();
      await screen(page, 'lk-human');
      const calls = await log14(page, '/api/assistant/call$');
      ok('B3 desk-help: "Call the manager" beside the number sends POST /api/assistant/call and the waiting screen follows', n === 1 && calls.length === 1);
      await page._ctx.close();
      const p2 = await m14({ screen: 'desk-help', noaskcall: '1' });
      await screen(p2, 'desk-help');
      await p2.waitForTimeout(600);
      ok('B3 desk-help: with call = false the screen has no call button (as before)', (await p2.locator('.call-manager').count()) === 0 && /\+41 61 555 01 23/.test((await p2.locator('#stage > .screen:last-child').innerText()).replace(/\s+/g, ' ')));
      await p2._ctx.close();
    }
  }
} catch (e) {
  ok('no exception', false, String(e && e.stack || e).split('\n').slice(0, 3).join(' | '));
}
ok('no page errors', errors.length === 0, errors.slice(0, 3).join(' | '));
await browser.close();
const failed = results.filter((r) => !r.pass).length;
console.log(`\n${results.length - failed} passed, ${failed} failed`);
process.exit(failed ? 1 : 0);
