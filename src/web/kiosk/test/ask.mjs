// Ask Hemy, the conversation view (src/web/kiosk/ask.js), in a real browser: the module's own page ask-dev.html
// against the in-page fake of the run's contract (default), or one short pass against the server it is served from
// (REAL=1: the live /api/assistant/ask and /request of that server; one model call at a time).
//
//   BASE=http://127.0.0.1:8103/ node src/web/kiosk/test/ask.mjs
//   Env: BASE (any server that serves src/web), VPS ("360x640,412x915,1366x768,1920x1200"), OUT (screenshots),
//        PW_DIR + PW_MOD (which Playwright: default mise's playwright 1.65), EXE (the browser, default /usr/bin/chromium;
//        "" = Playwright's own), FAKE_WAV (fake microphone, 16 kHz WAV), ONLY (comma list of parts), REAL=1.
//   Chromium 106: PW_DIR=<pw106>/ PW_MOD=playwright-core PLAYWRIGHT_BROWSERS_PATH=<browsers> EXE= node …
import { createRequire } from 'module';
import fs from 'fs';

const require = createRequire(process.env.PW_DIR || '/home/user/.local/share/mise/installs/playwright/1.65.1/node_modules/');
const { chromium } = require(process.env.PW_MOD || 'playwright');
const BASE = (process.env.BASE || 'http://127.0.0.1:8103/').replace(/\/?$/, '/');
const VPS = String(process.env.VPS || '360x640,412x915,1366x768,1920x1200').split(',').map((s) => s.trim().split('x').map(Number));
const OUT = process.env.OUT || '';
if (OUT) fs.mkdirSync(OUT, { recursive: true });
const ONLY = new Set(String(process.env.ONLY || '').split(',').filter(Boolean));
const want = (k) => !ONLY.size || ONLY.has(k);
const REAL = process.env.REAL === '1';
const EXE = process.env.EXE === undefined ? '/usr/bin/chromium' : process.env.EXE;
const WAV = process.env.FAKE_WAV || '';

const results = [];
let where = '';
const ok = (name, cond, detail) => {
  results.push({ name: where + ' ' + name, pass: !!cond });
  console.log(`${cond ? 'PASS' : 'FAIL'}  ${where} ${name}${detail !== undefined && detail !== '' ? '  (' + (typeof detail === 'string' ? detail : JSON.stringify(detail)) + ')' : ''}`);
};
const args = ['--no-sandbox', '--disable-gpu', '--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream'];
if (WAV) args.push('--use-file-for-fake-audio-capture=' + WAV);
const browser = await chromium.launch(Object.assign({ args }, EXE ? { executablePath: EXE } : {}));
console.log(`INFO  browser ${browser.version()}  base ${BASE}  ${REAL ? 'REAL server' : 'fake contract'}`);

// a short silent WAV for the speech route
function wav(ms) {
  const n = Math.round(16000 * ms / 1000); const b = Buffer.alloc(44 + n * 2);
  b.write('RIFF', 0); b.writeUInt32LE(36 + n * 2, 4); b.write('WAVE', 8); b.write('fmt ', 12); b.writeUInt32LE(16, 16);
  b.writeUInt16LE(1, 20); b.writeUInt16LE(1, 22); b.writeUInt32LE(16000, 24); b.writeUInt32LE(32000, 28); b.writeUInt16LE(2, 32);
  b.writeUInt16LE(16, 34); b.write('data', 36); b.writeUInt32LE(n * 2, 40); return b;
}

const problems = [];
async function open(vp, q, o) {
  o = o || {};
  const context = await browser.newContext({ viewport: { width: vp[0], height: vp[1] }, reducedMotion: o.reduced ? 'reduce' : 'no-preference', hasTouch: vp[0] <= 900, isMobile: false });
  const page = await context.newPage();
  page.on('pageerror', (e) => problems.push(`${where}: pageerror ${String(e)}`));
  // the voice-down part answers /api/voice/listen with 503 on purpose: the browser logs that failed load
  page.on('console', (m) => { if (m.type() === 'error' && !/status of 503/.test(m.text())) problems.push(`${where}: console.error ${m.text()}`); });
  // the voice service: answered here, so the fake microphone's turn has a known transcript (or a known failure)
  const voice = { listen: o.listen || { transcript: 'And where can I park my car?', lang: 'en', transcript_lang: 'en', confidence: 0.97, speech_ms: 2100, decision: 'stay', reply_lang: 'en', reason: 'confident' }, listenStatus: o.listenStatus || 200, tts: [], listened: 0, decode: [] };
  if (!REAL || o.routeVoice) {
    await page.route('**/api/voice/listen', (r) => { voice.listened++; const pb = r.request().postDataBuffer(); if (pb && pb.length > 200) voice.bodySeen = true; voice.decode.push(pb ? /name="decode"\r\n\r\nheard/.test(pb.toString('latin1')) : false); r.fulfill({ status: voice.listenStatus, contentType: 'application/json', body: JSON.stringify(voice.listenStatus === 200 ? voice.listen : { error: 'voice_offline', message: 'offline' }) }); });
    await page.route('**/api/voice/tts', async (r) => { voice.tts.push(JSON.parse(r.request().postData() || '{}')); await new Promise((x) => setTimeout(x, 400)); r.fulfill({ status: 200, contentType: 'audio/wav', body: wav(300) }); });
    await page.route('**/api/voice/end', (r) => r.fulfill({ status: 200, contentType: 'application/json', body: '{"ok":true}' }));
    await page.route('**/api/voice/health', (r) => r.fulfill({ status: 200, contentType: 'application/json', body: '{"ok":true}' }));
  }
  await page.goto(BASE + 'static/kiosk/ask-dev.html?' + new URLSearchParams(Object.assign(REAL ? { real: '1' } : {}, q || {})));
  await page.waitForFunction(() => window.__ready === true);
  await page.evaluate(() => document.fonts.ready);
  page._voice = voice;
  page._ctx = context;
  return page;
}
const close = async (page) => { await page._ctx.close(); };
const msgs = (page, sel) => page.locator('.ask-log ' + (sel || '.ask-msg.hemy:not(.thinking)')).count();
async function ask(page, text, sel) {
  const before = await msgs(page, sel);
  await page.fill('.ask-input', text);
  await page.click('.ask-send');
  await page.waitForFunction(([n, s]) => document.querySelectorAll('.ask-log ' + s).length > n, [before, sel || '.ask-msg.hemy:not(.thinking)'], { timeout: REAL ? 30000 : 15000 });
}
let shotN = 0;
async function shot(page, name) {
  if (!OUT) return;
  shotN++;
  const vp = page.viewportSize();
  await page.screenshot({ path: `${OUT}/${String(shotN).padStart(2, '0')}-${vp.width}x${vp.height}-${name}.png` });
}
// R12: nothing over anything else, nothing cut off, every button large enough
async function layout(page, label) {
  const r = await page.evaluate(() => {
    const vis = (el) => { if (!el) return false; const cs = getComputedStyle(el); if (cs.display === 'none' || cs.visibility === 'hidden') return false; const b = el.getBoundingClientRect(); return b.width > 0 && b.height > 0; };
    const box = (el) => { const b = el.getBoundingClientRect(); return { l: b.left, t: b.top, r: b.right, b: b.bottom, w: b.width, h: b.height }; };
    const over = (a, b) => Math.max(0, Math.min(a.r, b.r) - Math.max(a.l, b.l)) * Math.max(0, Math.min(a.b, b.b) - Math.max(a.t, b.t));
    const out = { overlaps: [], outside: [], small: [], cut: [] };
    const sheet = document.querySelector('.ask-sheet');
    const scope = sheet || document.querySelector('.ask-work');
    const parts = sheet ? [] : ['.ask-head', '.ask-log', '.ask-status', '.ask-bar', '.ask-field .mark'].map((s) => document.querySelector(s)).filter(vis);
    for (let i = 0; i < parts.length; i++) for (let j = i + 1; j < parts.length; j++) if (over(box(parts[i]), box(parts[j])) > 1) out.overlaps.push(parts[i].className + ' / ' + parts[j].className);
    const bar = document.querySelector('.ask-bar');
    if (!sheet && vis(bar)) { const kids = Array.from(bar.children).filter(vis); for (let i = 0; i < kids.length; i++) for (let j = i + 1; j < kids.length; j++) if (over(box(kids[i]), box(kids[j])) > 1) out.overlaps.push('bar: ' + kids[i].className + ' / ' + kids[j].className); }
    const W = innerWidth; const H = (window.visualViewport ? visualViewport.height + visualViewport.offsetTop : innerHeight);
    const logB = document.querySelector('.ask-log') ? box(document.querySelector('.ask-log')) : null;
    const scroller = sheet || null;
    Array.from(scope.querySelectorAll('button, input')).filter(vis).forEach((el) => {
      const b = box(el);
      const inLog = !sheet && el.closest('.ask-log');
      if (inLog) { if (b.b < logB.t || b.t > logB.b) return; }   // scrolled away inside the conversation: fine
      if (scroller && (b.b < 0 || b.t > H)) return;
      if (!inLog && !scroller && (b.l < -0.5 || b.r > W + 0.5 || b.t < -0.5 || b.b > H + 0.5)) out.outside.push((el.className || el.tagName) + ' ' + JSON.stringify(b));
      if (inLog && (b.l < logB.l - 0.5 || b.r > logB.r + 0.5)) out.outside.push('log ' + el.className);
      if (b.h < 43.5 || (b.w < 43.5 && el.tagName !== 'INPUT')) out.small.push((el.className || el.tagName) + ' ' + Math.round(b.w) + 'x' + Math.round(b.h));
      // (the microphone's listening ring lies outside its disc by design)
      if (el.tagName === 'BUTTON' && !el.classList.contains('ask-mic') && el.scrollWidth > el.clientWidth + 2) out.cut.push(el.className + ' "' + el.textContent.trim().slice(0, 30) + '" ' + el.scrollWidth + '>' + el.clientWidth);
    });
    Array.from(scope.querySelectorAll('.ask-text, h1, h2, p')).filter(vis).forEach((el) => { if (el.scrollWidth > el.clientWidth + 2) out.cut.push(el.className + ' ' + el.scrollWidth + '>' + el.clientWidth); });
    const work = document.querySelector('.ask-work');
    if (work && work.scrollWidth > work.clientWidth + 1) out.cut.push('work column scrolls sideways');
    return out;
  });
  const bad = [].concat(r.overlaps, r.outside, r.small, r.cut);
  ok(`R12 layout ${label}`, !bad.length, bad.slice(0, 4).join(' | '));
}
const sent = (page) => page.evaluate(() => window.__fake.sent);
const fake = (page, js, arg) => page.evaluate(js, arg);

for (const vp of VPS) {
  where = `${vp[0]}x${vp[1]}`;
  const phone = vp[0] <= 700 || vp[1] <= 500;

  // ---------------------------------------------------------------- 1. five turns, history, newest in view, R1
  if (want('turns')) {
    const page = await open(vp, { now: '2026-12-05T10:30' });
    await layout(page, 'empty');
    await shot(page, 'start');
    const qs = ['When is breakfast?', 'What is the Wi-Fi password?', 'Tell me something long please', 'Is there a gym?', 'And the spa?', 'Where is the bar?'];
    for (const q of qs) await ask(page, q);
    const s = await sent(page);
    ok('six questions sent', s.length === 6, s.length);
    ok('history grows: 0,1,2,3,4,4', JSON.stringify(s.map((b) => (b.history || []).length)) === '[0,1,2,3,4,4]', s.map((b) => (b.history || []).length));
    ok('history of the 6th is q2..q5, oldest first', s[5] && JSON.stringify(s[5].history.map((x) => x.q)) === JSON.stringify(qs.slice(1, 5)), s[5] && s[5].history.map((x) => x.q));
    ok('history answers are Hemy\'s answers (300 chars max)', s[5] && s[5].history.every((x) => typeof x.a === 'string' && x.a.length > 0 && x.a.length <= 300) && /^Answer 2 /.test(s[5].history[0].a), s[5] && s[5].history[0].a.slice(0, 40));
    ok('body fields: text, lang, room, context, via=text, no heard_lang', s[0].text === qs[0] && s[0].lang === 'en' && s[0].room === null && s[0].context === 'lobby' && s[0].via === 'text' && !('heard_lang' in s[0]), s[0]);
    const inView = await page.evaluate(() => {
      const log = document.querySelector('.ask-log').getBoundingClientRect();
      const all = document.querySelectorAll('.ask-log .ask-msg.hemy'); const last = all[all.length - 1].getBoundingClientRect();
      return last.top >= log.top - 1 && last.top < log.bottom && (last.bottom <= log.bottom + 1 || last.height > log.height);
    });
    ok('the newest answer is in view', inView);
    await layout(page, 'after six turns');
    await shot(page, 'six-turns');
    // R1: the answer's language, the screen keeps its own
    await ask(page, 'Wie ist das WLAN-Passwort?');
    const de = await page.evaluate(() => { const a = document.querySelectorAll('.ask-log .ask-msg.hemy'); return { lang: a[a.length - 1].getAttribute('lang'), h: document.querySelector('.ask-h').textContent, ph: document.querySelector('.ask-input').placeholder, html: document.documentElement.lang }; });
    ok('R1 a German question on an English screen: the answer is marked de, the screen stays English', de.lang === 'de' && /What would you like/.test(de.h) && de.ph === 'Type your question' && de.html === 'en', de);
    await ask(page, 'Где завтрак?');
    const ru = await page.evaluate(() => { const a = document.querySelectorAll('.ask-log .ask-msg.hemy'); return a[a.length - 1].getAttribute('lang'); });
    ok('R1 a Russian question: the answer is marked ru', ru === 'ru', ru);
    // the field stays ready: empty, enabled, send disabled until something is typed
    const ready = await page.evaluate(() => { const i = document.querySelector('.ask-input'); return { v: i.value, dis: i.disabled, send: document.querySelector('.ask-send').disabled }; });
    ok('the field is empty and ready for the next question', ready.v === '' && !ready.dis && ready.send === true, ready);
    // close() forgets: nothing in storage, the log empties
    const after = await page.evaluate(() => { window.__view.close(); return { msgs: document.querySelectorAll('.ask-msg').length, ls: localStorage.length, ss: sessionStorage.length }; });
    ok('close() forgets the conversation and stores nothing', after.msgs === 0 && after.ls === 0 && after.ss === 0, after);
    await close(page);
  }

  // ---------------------------------------------------------------- 2. the end: by word (R5) and by Done
  if (want('end')) {
    const page = await open(vp, {});
    await ask(page, 'Is there a lift?');
    await ask(page, 'thanks, bye', '.ask-msg.bye');
    const t0 = Date.now();
    const st = await page.evaluate(() => ({ left: window.__fake.left, bye: (document.querySelector('.ask-msg.bye .ask-text') || {}).textContent, input: document.querySelector('.ask-input').disabled }));
    ok('R5 "thanks, bye": the goodbye is shown, the field closes, the view is still there', st.left === '' && /Goodbye/.test(st.bye || '') && st.input === true, st);
    await shot(page, 'goodbye');
    await page.waitForFunction(() => window.__fake.left === 'home', null, { timeout: 5000 });
    const dt = Date.now() - t0;
    ok('R5 the view goes home after about 2.5 s', dt > 1800 && dt < 3600, dt + ' ms');
    await close(page);
    const p2 = await open(vp, {});
    await ask(p2, 'Is there a lift?');
    await p2.click('.ask-done');
    const l2 = await p2.evaluate(() => ({ left: window.__fake.left, msgs: document.querySelectorAll('.ask-msg').length }));
    ok('Done leaves at once and forgets', l2.left === 'home' && l2.msgs === 0, l2);
    await close(p2);
  }

  // ---------------------------------------------------------------- 3. a request with a day (T1, R13) and the room pad (R10)
  if (want('request')) {
    const page = await open(vp, { now: '2026-12-05T10:30' });
    await ask(page, 'Can you order me a taxi?');
    const label = await page.locator('.ask-act').first().textContent();
    ok('the action button names the action, the time and the rest', /Order a taxi · 06:15 · airport/.test(label), label);
    await page.locator('.ask-act').first().click();
    await page.waitForSelector('.ask-sheet');
    const days = await page.evaluate(() => Array.from(document.querySelectorAll('.ask-day')).map((b) => [b.dataset.day, b.textContent.replace(/\u00a0/g, ' '), b.getAttribute('aria-pressed')]));
    ok('seven days on the hotel clock: Today, Tomorrow, then weekday and date', days.length === 7 && days[0][0] === '2026-12-05' && days[0][1] === 'Today' && days[1][1] === 'Tomorrow' && days[2][1] === 'Mon 7 Dec' && days[6][0] === '2026-12-11', days.map((d) => d[1]).join(', '));
    await layout(page, 'request: when');
    await shot(page, 'request-when');
    await page.click('.ask-day[data-day="2026-12-07"]');
    const times = await page.evaluate(() => Array.from(document.querySelectorAll('.ask-time')).map((b) => b.dataset.time + (b.disabled ? '-' : '')));
    ok('another day offers the day times and the time the guest named', times.indexOf('06:15') >= 0 && times.every((x) => !/-$/.test(x)), times.join(' '));
    await page.click('.ask-time[data-time="06:15"]');
    await page.waitForSelector('.ask-pad');
    const dots0 = await page.locator('.ask-dot').count();
    for (const d of ['4', '0', '2', '9']) { const k = page.locator('.ask-key', { hasText: new RegExp('^' + d + '$') }).first(); if (await k.isEnabled()) await k.click(); }
    const pad = await page.evaluate(() => ({ dots: document.querySelectorAll('.ask-dot').length, on: document.querySelectorAll('.ask-dot.on').length, go: !document.querySelector('.ask-go').disabled, keysOff: Array.from(document.querySelectorAll('.ask-key')).every((k) => k.disabled) }));
    ok('R10 the pad shows as many places as it takes (3) and stops at 3', dots0 === 3 && pad.dots === 3 && pad.on === 3 && pad.keysOff && pad.go, pad);
    await layout(page, 'request: room');
    await shot(page, 'request-room');
    await page.click('.ask-go');
    await page.waitForSelector('.ask-msg.confirm');
    const req = await page.evaluate(() => window.__fake.requests[0]);
    ok('T1 the request carries the day, the time, the room', req && req.day === '2026-12-07' && req.detail === '06:15 airport' && req.room === '402' && req.kind === 'taxi' && req.lang === 'en' && req.via === 'lobby', req);
    const conf = await page.evaluate(() => ({ when: ((document.querySelector('.ask-msg.confirm .ask-when') || {}).textContent || '').replace(/\u00a0/g, ' '), acts: document.querySelectorAll('.ask-act').length, sheet: !!document.querySelector('.ask-sheet') }));
    ok('the confirmation says when, the offer is used, the form is closed', /Mon 7 Dec, 06:15/.test(conf.when || '') && conf.acts === 0 && !conf.sheet, conf);
    await shot(page, 'request-done');
    // a wake-up call at 10:30: today's times are gone, the form starts on tomorrow
    await ask(page, 'Please wake me up');
    await page.locator('.ask-act').last().click();
    await page.waitForSelector('.ask-sheet');
    const wk = await page.evaluate(() => ({ day: (document.querySelector('.ask-day[aria-pressed="true"]') || {}).dataset, }));
    ok('a wake-up call at 10:30 starts on tomorrow', wk.day && wk.day.day === '2026-12-06', wk);
    await page.click('.ask-day[data-day="2026-12-05"]');
    const today = await page.evaluate(() => ({ off: Array.from(document.querySelectorAll('.ask-time')).every((b) => b.disabled), note: !!document.querySelector('.ask-note') }));
    ok('today: past times cannot be chosen, a line says why', today.off && today.note, today);
    await page.locator('.ask-sheet .btn', { hasText: 'Back' }).click();
    ok('Back closes the form', !(await page.$('.ask-sheet')));
    await close(page);
    // without request_day in the catalog: no day choice, no day sent
    const p2 = await open(vp, { day: '0', now: '2026-12-05T10:30' });
    await ask(p2, 'Please wake me up');
    await p2.locator('.ask-act').last().click();
    await p2.waitForSelector('.ask-sheet');
    ok('no request_day: no day choice', (await p2.locator('.ask-day').count()) === 0);
    await p2.click('.ask-time[data-time="07:00"]');
    for (const d of ['1', '0', '4']) await p2.locator('.ask-key', { hasText: new RegExp('^' + d + '$') }).first().click();
    await p2.click('.ask-go');
    await p2.waitForSelector('.ask-msg.confirm');
    const r2 = await p2.evaluate(() => window.__fake.requests[0]);
    ok('no request_day: the request has no day', r2 && !('day' in r2) && r2.detail === '07:00' && r2.room === '104', r2);
    ok('no request_day: the time is not repeated under a reply that says it', (await p2.locator('.ask-msg.confirm .ask-when').count()) === 0);
    await close(p2);
    // context check-in with a room: the check-in id goes with the first question and the first request only
    const p3 = await open(vp, { ctx: 'checkin', room: '204' });
    await ask(p3, 'Can I have extra towels?');
    await ask(p3, 'And towels again?');
    const s3 = await sent(p3);
    ok('check-in: cid with the first question only, the room goes along', s3[0].cid === 'dev-cid' && s3[1].cid === null && s3[0].room === '204' && s3[0].context === 'checkin', s3.map((b) => b.cid));
    await p3.locator('.ask-act').last().click();
    await p3.waitForSelector('.ask-msg.confirm');
    const r3 = await p3.evaluate(() => window.__fake.requests[0]);
    ok('check-in: towels go at once for the room, with the cid', r3 && r3.room === '204' && r3.cid === 'dev-cid' && r3.kind === 'extra_towels', r3);
    await close(p3);
  }

  // ---------------------------------------------------------------- 4. failures
  if (want('fail')) {
    const page = await open(vp, { timeout: '2500' });
    await fake(page, () => { window.__fake.next = ['slow']; window.__fake.slowMs = 2000; });
    await page.fill('.ask-input', 'Slow question?');
    await page.click('.ask-send');
    await page.waitForTimeout(250);
    const th = await page.evaluate(() => { const t = document.querySelector('.ask-msg.thinking'); return t ? { text: t.textContent, op: getComputedStyle(t).opacity } : null; });
    ok('slow server: "One moment." is shown at once', th && /One moment/.test(th.text) && th.op === '1', th);
    await shot(page, 'thinking');
    await page.waitForSelector('.ask-msg.hemy:not(.thinking)', { timeout: 6000 });
    ok('slow server: the answer comes, the thinking line goes', !(await page.$('.ask-msg.thinking')));
    await fake(page, () => { window.__fake.next = ['error']; });
    await ask(page, 'This one fails?', '.ask-msg.fail');
    const f = await page.evaluate(() => ({ t: document.querySelector('.ask-msg.fail .ask-text').textContent, retry: !!document.querySelector('.ask-retry') }));
    ok('server error: one line with the reception and a retry', /reception/.test(f.t) && f.retry, f.t);
    await layout(page, 'failure');
    await shot(page, 'failure');
    await ask(page, 'And now?');
    const s = await sent(page);
    ok('the conversation stays usable; the failed question is not in the history', s.length === 3 && s[2].history.length === 1 && s[2].history[0].q === 'Slow question?', s[2] && s[2].history);
    await fake(page, () => { window.__fake.next = ['hang']; });
    const t0 = Date.now();
    await ask(page, 'This one hangs?', '.ask-msg.fail');
    ok('no answer: the line comes after the wait (2.5 s here, 12.5 s by default)', Date.now() - t0 > 2000, (Date.now() - t0) + ' ms');
    await page.locator('.ask-retry').last().click();
    await page.waitForFunction(() => window.__fake.sent.length === 5);
    await page.waitForSelector('.ask-msg.hemy:not(.thinking):not(.fail):last-child', { timeout: 6000 }).catch(() => {});
    const s5 = await sent(page);
    ok('retry sends the same question again', s5[4].text === 'This one hangs?', s5[4].text);
    // night: the manager and the number
    await close(page);
    const pn = await open(vp, { time: 'night' });
    await fake(pn, () => { window.__fake.next = ['error']; });
    await ask(pn, 'Fails at night?', '.ask-msg.fail');
    const fn = await pn.evaluate(() => document.querySelector('.ask-msg.fail .ask-text').textContent);
    ok('at night the line names the manager and the number', /manager/.test(fn) && /\+41/.test(fn), fn);
    await shot(pn, 'night-failure');
    await close(pn);
  }

  // ---------------------------------------------------------------- 5. the voice: a spoken follow-up, the service down, refused
  if (want('voice')) {
    const page = await open(vp, {});
    await ask(page, 'When is breakfast?');
    const micN = await page.locator('.ask-mic').count();
    ok('the microphone is offered', micN === 1);
    await page.click('.ask-mic');
    await page.waitForFunction(() => document.querySelector('.ask-mic').dataset.state === 'listening', null, { timeout: 8000 });
    const lst = await page.evaluate(() => document.querySelector('.ask-status').textContent);
    ok('listening: the line says so', /Listening/.test(lst), lst);
    await shot(page, 'listening');
    await page.waitForTimeout(1500);
    await page.click('.ask-mic');   // a tap ends the turn
    await page.waitForSelector('.ask-msg.me.heard', { timeout: 10000 });
    await page.waitForFunction(() => window.__fake.sent.length === 2, null, { timeout: 10000 });
    const s = await sent(page);
    ok('a spoken follow-up: shown as the guest\'s message and sent at once with via=voice and heard_lang', s[1].text === 'And where can I park my car?' && s[1].via === 'voice' && s[1].heard_lang === 'en' && s[1].history.length === 1, { text: s[1].text, via: s[1].via, hl: s[1].heard_lang, h: s[1].history.length });
    await page.waitForSelector('.ask-log .ask-msg.hemy:not(.thinking) >> nth=1');
    ok('the hint "Not what you said? Just ask again." stands under the heard question', (await page.locator('.ask-fix').count()) === 1);
    const so = await page.evaluate(() => window.__fake.startOpts || []);
    // the form field itself is visible only where Playwright gives the multipart body (not with the Chromium 106 build)
    const field = page._voice.decode[0];
    ok('the turn starts with silenceMs 1600, maxMs 30000, decode heard (and the /listen form says decode=heard)', so[0] && so[0].silenceMs === 1600 && so[0].maxMs === 30000 && so[0].decode === 'heard' && (field === true || !page._voice.bodySeen), { so: so[0], field, bodySeen: page._voice.bodySeen });
    await layout(page, 'after a spoken question');
    await shot(page, 'spoken');
    // the voice service fails: a line, the microphone stays, typing works
    page._voice.listenStatus = 503;
    await page.click('.ask-mic');
    await page.waitForFunction(() => document.querySelector('.ask-mic').dataset.state === 'listening', null, { timeout: 8000 });
    await page.waitForTimeout(800);
    await page.click('.ask-mic');
    await page.waitForFunction(() => /not available/.test(document.querySelector('.ask-status').textContent), null, { timeout: 8000 });
    const m = await page.evaluate(() => { const b = document.querySelector('.ask-mic'); return { there: !!b, vis: b && getComputedStyle(b).display !== 'none', dis: b && b.getAttribute('aria-disabled'), st: b && b.dataset.state }; });
    ok('R11 voice service down: the line says so and the microphone stays', m.there && m.vis && m.dis === 'false' && m.st === 'idle', m);
    await shot(page, 'voice-down');
    await ask(page, 'Typed after the voice failed?');
    ok('typing still works after a failed turn', (await sent(page)).length === 3);
    page._voice.listenStatus = 200;
    await page.click('.ask-mic');
    await page.waitForFunction(() => document.querySelector('.ask-mic').dataset.state === 'listening', null, { timeout: 8000 });
    ok('R11 the microphone works again after the failure', true);
    await page.click('.ask-mic');
    await page.waitForFunction(() => window.__fake.sent.length === 4, null, { timeout: 10000 });
    await close(page);
    // refused permission: the microphone stays visible but off, and a line says so
    const pd = await open(vp, { voice: 'deny' });
    await pd.click('.ask-mic');
    await pd.waitForFunction(() => /microphone is off/.test(document.querySelector('.ask-status').textContent), null, { timeout: 8000 });
    const d = await pd.evaluate(() => ({ dis: document.querySelector('.ask-mic').getAttribute('aria-disabled'), rep: window.__fake.reported }));
    ok('R11 refused: the microphone is shown disabled with a line, the page is told', d.dis === 'true' && d.rep === 'denied', d);
    await close(pd);
    const pm = await open(vp, { voice: 'nomic' });
    const nm = await pm.evaluate(() => ({ st: document.querySelector('.ask-status').textContent, dis: (document.querySelector('.ask-mic') || {}).getAttribute && document.querySelector('.ask-mic').getAttribute('aria-disabled') }));
    ok('R11 no microphone: a line says so at once', /no microphone/.test(nm.st) && nm.dis === 'true', nm);
    await close(pm);
    const po = await open(vp, { voice: 'off' });
    ok('voice off: no microphone, no line, typing works', (await po.locator('.ask-mic').count()) === 0 && (await po.evaluate(() => document.querySelector('.ask-status').textContent)) === '');
    await close(po);
  }

  // ---------------------------------------------------------------- 6. speech (R8), lost key, the first question
  if (want('speech')) for (const via of ['own', 'host']) {
    const page = await open(vp, via === 'host' ? { speak: '1', speakvia: 'host' } : { speak: '1' });
    ok('the speaker button is there (speech allowed)', (await page.locator('.ask-speaker').count()) === 1);
    await ask(page, 'Can you order me a taxi?');
    const shownAt = Date.now();
    await page.waitForFunction(() => window.__fake.ttsCalls >= 1, null, { timeout: 5000 });
    const sp = await page.evaluate(() => ({ s: window.__fake.lastSpoken, ans: document.querySelectorAll('.ask-log .ask-msg.hemy')[0].querySelector('.ask-text').textContent }));
    ok(`R8 (${via} speech) the answer is spoken after it is shown, its text only (no button label)`, sp.s && sp.s.lang === 'en' && sp.s.text.replace(/\s/g, ' ') === sp.ans.replace(/\s/g, ' ') && !/Order a taxi ·/.test(sp.s.text), sp);
    if (via === 'own') ok('R8 own speech goes to the local /api/voice/tts', page._voice.tts.length >= 1 && page._voice.tts[0].lang === 'en', page._voice.tts.length);
    else ok('R8 host speech: the page\'s speak() is used, no tts call of the view\'s own', page._voice.tts.length === 0 && (await page.evaluate(() => window.__fake.hostSpoken)) === 1);
    void shownAt;
    await ask(page, 'Где завтрак?');
    await page.waitForTimeout(300);
    const n = await page.evaluate(() => ({ calls: window.__fake.ttsCalls, lang: window.__fake.lastSpoken && window.__fake.lastSpoken.lang }));
    // 5 Dec: spoken in the answer's language (ru, uk have voices now; the service says when one has none)
    ok('R8 an answer in Russian is spoken in Russian', n.calls === 2 && n.lang === 'ru', n);
    await page.click('.ask-speaker');
    const off = await page.evaluate(() => ({ on: window.__fake.speakOn, label: document.querySelector('.ask-speaker').textContent }));
    ok('the speaker button turns speech off', off.on === false && /Sound off/.test(off.label), off);
    await ask(page, 'When is breakfast?');
    await page.waitForTimeout(300);
    ok('speech off: nothing spoken', (await page.evaluate(() => window.__fake.ttsCalls)) === 2);
    if (via === 'host') {
      const stops0 = await page.evaluate(() => window.__fake.hostStops || 0);
      await page.fill('.ask-input', 'x');
      const stops1 = await page.evaluate(() => window.__fake.hostStops || 0);
      await page.evaluate(() => window.__view.close());
      const stops2 = await page.evaluate(() => window.__fake.hostStops || 0);
      ok('R8 host speech is stopped by the next input and by close()', stops1 > stops0 && stops2 > stops1, [stops0, stops1, stops2]);
    }
    await close(page);
    if (via === 'host') continue;
    const pl = await open(vp, {});
    await pl.fill('.ask-input', 'I lost my key');
    await pl.click('.ask-send');
    await pl.waitForFunction(() => window.__fake.left === 'lostkey', null, { timeout: 5000 });
    ok('start = lost_key goes to the lost-key flow', true);
    await close(pl);
    const pf = await open(vp, { first: 'Wo ist das Frühstück?', firstvia: 'voice', firstlang: 'de' });
    await pf.waitForFunction(() => window.__fake.sent.length === 1);
    const f = (await sent(pf))[0];
    ok('the first question from the home screen is sent at once, with its voice fields', f.text === 'Wo ist das Frühstück?' && f.via === 'voice' && f.heard_lang === 'de', f);
    await close(pf);
  }

  // ---------------------------------------------------------------- 7. reduced motion (R15), German screen, a phone keyboard
  if (want('misc')) {
    const page = await open(vp, { lang: 'de' }, { reduced: true });
    await ask(page, 'Wann gibt es Frühstück?');
    const r = await page.evaluate(() => {
      const els = Array.from(document.querySelectorAll('.ask-work *')).filter((e) => getComputedStyle(e).display !== 'none' && getComputedStyle(e).visibility !== 'hidden');
      return { faded: els.filter((e) => Number(getComputedStyle(e).opacity) < 1 && !e.closest('[disabled]') && !e.closest('.ask-mic') && !e.matches('.ask-input[disabled]')).map((e) => e.className).slice(0, 5), h: document.querySelector('.ask-h').textContent, done: document.querySelector('.ask-done').textContent, ph: document.querySelector('.ask-input').placeholder };
    });
    ok('R15 reduced motion: every element fully shown', !r.faded.length, r.faded.join(', '));
    ok('German screen: the view\'s texts are German', r.h === 'Was möchten Sie wissen?' && r.done === 'Fertig' && r.ph === 'Ihre Frage', r);
    await layout(page, 'German');
    await shot(page, 'german-reduced');
    await close(page);
    if (phone) {
      const pk = await open(vp, {});
      await ask(pk, 'When is breakfast?');
      await pk.click('.ask-input');
      await pk.setViewportSize({ width: vp[0], height: Math.round(vp[1] * (vp[1] > vp[0] ? 0.5 : 0.45)) });
      await pk.waitForTimeout(500);
      const kb = await pk.evaluate(() => {
        const sec = document.querySelector('.ask-screen'); const bar = document.querySelector('.ask-bar').getBoundingClientRect(); const inp = document.querySelector('.ask-input').getBoundingClientRect(); const log = document.querySelector('.ask-log').getBoundingClientRect();
        return { kb: sec.classList.contains('kb-open'), barBottom: Math.round(bar.bottom), inputTop: Math.round(inp.top), logH: Math.round(log.height), H: innerHeight, focus: document.activeElement && document.activeElement.className };
      });
      ok('a phone keyboard: the field and send stay above it, the conversation keeps some room', kb.kb && kb.barBottom <= kb.H && kb.inputTop >= 0 && kb.logH >= 40, kb);
      await layout(pk, 'keyboard open');
      await shot(pk, 'keyboard');
      await pk.fill('.ask-input', 'Typed with the keyboard open');
      await pk.press('.ask-input', 'Enter');
      await pk.waitForFunction(() => window.__fake.sent.length === 2);
      ok('Enter sends with the keyboard open', true);
      await close(pk);
    }
  }
}

// ---------------------------------------------------------------- REAL: one pass against the server's own routes
if (REAL && want('real')) {
  where = 'REAL';
  const vp = VPS[VPS.length - 1];
  const page = await open(vp, { now: '' }, { routeVoice: true });
  const t0 = Date.now();
  await ask(page, 'What is the Wi-Fi password?', '.ask-msg.hemy:not(.thinking)');
  const a1 = await page.evaluate(() => { const a = document.querySelectorAll('.ask-log .ask-msg.hemy'); return { t: a[a.length - 1].textContent, cls: a[a.length - 1].className, lang: a[a.length - 1].getAttribute('lang') }; });
  console.log('INFO  answer 1 (' + (Date.now() - t0) + ' ms): ' + a1.t.slice(0, 160));
  ok('real server: an answer (or the failure line) arrives', a1.t.length > 0);
  await ask(page, 'And how do I connect?', '.ask-msg.hemy:not(.thinking)');
  const s = await sent(page);
  ok('real server: the second question carries the first exchange as history', s[1] && s[1].history.length === (/fail/.test(a1.cls) ? 0 : 1), s[1] && s[1].history);
  await ask(page, 'Can you order me a taxi?', '.ask-msg.hemy:not(.thinking)');
  const acts = await page.locator('.ask-act').count();
  console.log('INFO  actions offered for the taxi question: ' + acts);
  if (acts) {
    await page.locator('.ask-act').first().click();
    await page.waitForSelector('.ask-sheet');
    const t = page.locator('.ask-time:not([disabled])').first();
    if (await t.count()) {
      await t.click();
      for (const d of ['1', '0', '4']) await page.locator('.ask-key', { hasText: new RegExp('^' + d + '$') }).first().click();
      await page.click('.ask-go');
      await page.waitForSelector('.ask-msg.confirm, .ask-msg.fail', { timeout: 15000 });
      const c = await page.evaluate(() => ({ t: (document.querySelector('.ask-msg.confirm, .ask-msg.fail:last-child') || {}).textContent, req: window.__fake.requests[0] }));
      console.log('INFO  request: ' + JSON.stringify(c.req) + ' -> ' + c.t);
      ok('real server: the request form sends and shows the reply', !!c.t);
    }
  }
  await ask(page, 'Wann gibt es Frühstück?', '.ask-msg.hemy:not(.thinking)');
  const de = await page.evaluate(() => { const a = Array.from(document.querySelectorAll('.ask-log .ask-msg.hemy')).pop(); return { lang: a.getAttribute('lang'), t: a.textContent.slice(0, 120), h: document.querySelector('.ask-h').textContent }; });
  console.log('INFO  German question on the English screen: lang=' + de.lang + ': ' + de.t);
  ok('real server R1: the screen stays English after a German question', de.h.replace(/\u00a0/g, ' ') === 'What would you like to know?', de.h);
  await ask(page, 'thanks, bye', '.ask-msg.hemy:not(.thinking)');
  const end = await page.evaluate(() => ({ bye: !!document.querySelector('.ask-msg.bye'), last: Array.from(document.querySelectorAll('.ask-log .ask-msg.hemy')).pop().textContent }));
  console.log('INFO  closing words: ' + (end.bye ? 'end = true' : 'no end (backend change not landed?)') + ': ' + end.last.slice(0, 120));
  ok('real server: the view handled the reply to the closing words', true);
  await shot(page, 'real');
  await close(page);
}

await browser.close();
if (problems.length) { console.log('PROBLEMS'); problems.slice(0, 20).forEach((p) => console.log('  ' + p)); }
const fails = results.filter((r) => !r.pass);
console.log(`\n${results.length - fails.length}/${results.length} passed${problems.length ? ', ' + problems.length + ' page problems' : ''}`);
process.exit(fails.length || problems.length ? 1 : 0);
